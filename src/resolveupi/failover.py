"""Sarvam first, then at most one try with Gemini, inside the request's time budget.

Gemini takes over only when the PROVIDER fails: no answer in time, no connection, a server error, a rate limit, a refused
key or an unreadable reply. It never takes over because a request was wrong, the model used up its tokens, content was
blocked, or an agent's checks rejected an answer. Both providers get the same prompts and their answers pass the same
checks. A provider that failed is skipped for the rest of the case, and a rate-limited one until its cooldown ends; there
is one key per provider and no retry of a refused call. Without a second provider this only applies the time budget.

Gemini is on its free tier, so it may only ever see the synthetic DEVELOPMENT cases: the complaint must be, character for
character, one of data/cases/complaints_dev.json (see `complaint`). Anything typed, edited or read from an image that differs
stays with Sarvam. Without that mark the answer is no.
"""
import json
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from urllib.parse import unquote, urlsplit

from . import apilog, budget
from .config import ROOT
from .llm import LLMError, OpenAICompatLLM, SarvamHTTP

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
ELIGIBLE = ("timeout", "network", "server", "rate_limit", "auth", "bad_response")
NAMES = {"sarvam": "Sarvam", "gemini": "Gemini"}
WHY = {"timeout": "no answer in time", "network": "could not be reached", "server": "server error",
       "rate_limit": "rate limit", "auth": "key or credit refused", "bad_response": "unreadable reply",
       "deadline": "no time left", "not_dev": "only development cases may be sent to it"}
MIN_CALL = 3.0           # with less than this there is no point in starting a call
SECONDARY_MIN = 8.0      # the primary's limit leaves at least this much for the second provider
MAX_COOLDOWN = 600.0

_timeout: ContextVar[float] = ContextVar("model_call_timeout", default=60.0)


@lru_cache(maxsize=1)
def development_texts() -> frozenset:
    try:
        cases = json.loads((ROOT / "data" / "cases" / "complaints_dev.json").read_text(encoding="utf-8"))["complaints"]
        return frozenset(case["text"].strip() for case in cases)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return frozenset()                      # cannot check, so nothing is allowed


@contextmanager
def complaint(text, extra_ok: bool = True):
    """Say which complaint the model calls inside this block are about. The second provider needs a development case."""
    with budget.ensure() as case:
        before = case.synthetic
        case.synthetic = extra_ok and isinstance(text, str) and text.strip() in development_texts()
        try:
            yield case.synthetic
        finally:
            case.synthetic = before


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):          # a redirect could carry the key somewhere else
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def bounded_urlopen(request: urllib.request.Request) -> bytes:
    """Like llm._urlopen, but the whole call ends after the current limit (urllib's own timeout is per socket read)."""
    limit, out = _timeout.get(), {}

    def work():
        try:
            with _OPENER.open(request, timeout=limit) as response:
                out["ok"] = (response.status, response.read())
        except BaseException as exc:            # handed to the caller's thread below
            out["error"] = exc

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(limit)
    if "error" in out:
        raise out["error"]
    if "ok" not in out:
        raise TimeoutError                      # the abandoned call may still finish at the provider
    status, raw = out["ok"]
    apilog.note_status(status)
    return raw


bounded_urlopen.is_network = True


class FailoverLLM:
    is_mock = False

    def __init__(self, primary, secondary=None, primary_timeout: float = 20.0, secondary_timeout: float = 15.0,
                 clock=time.monotonic):
        self.primary, self.secondary = primary, secondary
        self._limits = {"primary": primary_timeout, "secondary": secondary_timeout}
        self._clock = clock
        self._cooldown: dict = {}               # role -> time it may be called again (per server instance)

    def __repr__(self):
        return f"FailoverLLM(primary={self.primary!r}, secondary={self.secondary!r})"

    @property
    def model(self):
        return self.primary.model

    @property
    def usage(self) -> dict:
        clients = [c for c in (self.primary, self.secondary) if c is not None]
        return {k: sum(c.usage[k] for c in clients) for k in ("input_tokens", "output_tokens")}

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        with budget.ensure() as case:
            return self._complete(case, system, user, max_tokens)

    def _complete(self, case, system, user, max_tokens) -> str:
        paired = self.secondary is not None and case.synthetic
        roles = [("primary", self.primary)] + ([("secondary", self.secondary)] if paired else [])
        failures, reason = [], None
        for role, client in roles:
            tags = {"provider": client.provider, "model": client.model, "role": role,
                    "fallback_reason": reason if role == "secondary" else None}
            skip = case.down.get(role) or ("rate_limit" if self._cooldown.get(role, 0) > self._clock() else None)
            limit = self._limit(case, role, paired)
            if not skip and limit < MIN_CALL:
                skip = "deadline"
            if skip:
                self._not_sent(tags, skip)
                reason = f"{NAMES[client.provider]}: {WHY[skip]}"
                failures.append(reason)
                continue
            try:
                with apilog.tag(**tags), _call_limit(limit):
                    return client.complete(system, user, max_tokens=max_tokens)
            except LLMError as exc:
                apilog.amend_last(error_kind=exc.kind)
                if not paired:
                    if self.secondary is not None and exc.kind in ELIGIBLE:     # say why there was no second try
                        self._not_sent({"provider": self.secondary.provider, "model": self.secondary.model,
                                        "role": "secondary", "fallback_reason": None}, "not_dev")
                    raise
                if exc.kind not in ELIGIBLE:
                    raise
                case.down[role] = exc.kind
                if exc.kind == "rate_limit":
                    self._cooldown[role] = self._clock() + min(MAX_COOLDOWN, max(1.0, exc.retry_after or 60.0))
                reason = f"{NAMES[client.provider]}: {WHY[exc.kind]}" + (f" (HTTP {exc.status})" if exc.status else "")
                failures.append(reason)
        raise LLMError("No language model was available. " + "; ".join(failures), kind="unavailable")

    def _limit(self, case, role: str, paired: bool) -> float:
        left = case.for_model(apilog.tags().get("agent"))
        cap = self._limits[role] if paired else 60.0
        if left is None:
            return cap
        if paired and role == "primary":
            cap = min(cap, max(MIN_CALL, left - SECONDARY_MIN))
        return min(cap, left)

    def _not_sent(self, tags: dict, why: str) -> None:
        with apilog.tag(**tags):
            apilog.record({"kind": "llm", "system": NAMES[tags["provider"]] + " API", "method": "", "path": "",
                           "status": None, "outcome": "skipped: " + WHY[why], "latency_ms": None, "at": apilog.now(),
                           "transport": "not_sent", "response": None})


@contextmanager
def _call_limit(seconds: float):
    token = _timeout.set(seconds)
    try:
        yield
    finally:
        _timeout.reset(token)


def is_google_api(url) -> bool:
    """Whether calls to this base URL would reach Google's APIs. Judged on the host the connection goes to, not on the text of
    the URL: urllib decodes %-escapes in the host, and IDNA folds look-alike letters and dots. An unreadable URL counts as
    Google, so a doubtful setting is refused."""
    try:
        parts = urlsplit(url or "")
        if "@" in parts.netloc or "\\" in parts.netloc:
            return True
        host = unquote(parts.hostname or "").encode("idna").decode("ascii").lower().rstrip(".")
    except (ValueError, UnicodeError):
        return True
    return not host or host == "googleapis.com" or host.endswith(".googleapis.com")


def make_llm(config, allow_fallback: bool = True, transport=bounded_urlopen):
    """The app's model client: Sarvam, with Gemini behind it only when LLM_FALLBACK=gemini and a key is set."""
    primary = SarvamHTTP(config.sarvam_api_key, config.sarvam_model, transport=transport)
    secondary = None
    if allow_fallback and config.llm_fallback == "gemini" and config.gemini_api_key:
        secondary = OpenAICompatLLM(GEMINI_URL, config.gemini_api_key, config.gemini_model, transport=transport,
                                    provider="gemini", label="Gemini API", reasoning_effort="low")
    return FailoverLLM(primary, secondary, config.llm_primary_timeout, config.llm_secondary_timeout)
