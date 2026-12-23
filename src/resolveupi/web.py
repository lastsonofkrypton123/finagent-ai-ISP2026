"""One small web server: serves the website in website/ and runs the Intake Agent behind a Supabase sign-in.

    python tools/run_web.py                  # model from .env (LLM_PROVIDER=sarvam uses SARVAM_API_KEY)
    python tools/run_web.py --sarvam         # force Sarvam
    python tools/run_web.py --port 8080

POST /api/intake {"complaint": "...", "language_hint": "en|hi|gu|hinglish"} needs the header
`Authorization: Bearer <Supabase access token>`. The token is checked by asking Supabase
(GET /auth/v1/user) with the publishable key, so no secret key is held here. If sign-in is not
configured the endpoint answers 503 and never runs the model (it fails closed). `--no-auth` switches
the check off for local development only, and only on 127.0.0.1.

The server and the site share one origin, so the browser needs no CORS. `--allow-origin` lets a site
on another origin call /api (exact match; a list may be comma separated). Nothing is stored and
complaint text is never logged. Synthetic complaints only. The agent extracts a claim; it decides,
sends and moves nothing. Standard library only.
"""
import argparse
import hashlib
import json
import os
import threading
import time
import uuid
import urllib.error
import urllib.request
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Optional

from .agents.communication import draft_reply
from .agents.intake import process_complaint
from .agents.intake_model import make_intake_model
from .bank_client import make_banking
from .mock_models import ScriptedDecisionModel, ScriptedIntakeModel, ScriptedReplyModel
from .ocr import MAX_IMAGE_BYTES, MAX_TEXT, SarvamVisionOCR, ScriptedOCR
from .orchestrator import Pipeline
from .store import DEV_REF, UUID_RE, RunStore, StoreError
from .decisions import READERS, RESOLVERS, STAFF, OfficerDecisions, RoleGate
from .vocab import ACTIONS
from .config import ROOT, load_config, parse_env_text
from .llm import LLMError, get_llm
from . import budget, failover

SITE = ROOT / "website"
MAX_BODY = 16 * 1024
MAX_OCR_BODY = MAX_IMAGE_BYTES * 4 // 3 + 4096   # base64 of the largest image, plus the JSON around it
MAX_COMPLAINT = 2000
LANGUAGES = ("auto", "en", "hi", "gu", "hinglish", "bn", "ta", "te", "kn", "ml", "mr", "pa", "or")
# Until the Decision Agent exists the reply can only acknowledge the complaint: no outcome, amount or cause.
ACKNOWLEDGEMENT_ONLY = {"root_cause": None, "expected_action": "escalate_pending_review", "escalate": True,
                         "compensation_inr": None}
IST = timezone(timedelta(hours=5, minutes=30))
# Fixed, so the answer does not depend on the Windows registry (a wrong .js type breaks module scripts).
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
        ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
        ".jpg": "image/jpeg", ".webm": "video/webm", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}
LOOPBACK = ("127.0.0.1", "::1", "localhost")

Transport = Callable[[urllib.request.Request], bytes]


def _urlopen(request: urllib.request.Request) -> bytes:
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.read()


class RateLimit:
    """At most `per_minute` calls per client a minute and `per_hour` in all. In memory, per process."""

    def __init__(self, per_minute: int = 6, per_hour: int = 120, clock=time.monotonic):
        self.per_minute, self.per_hour, self._clock = per_minute, per_hour, clock
        self._by_client, self._all = {}, []
        self._lock = threading.Lock()

    def allow(self, client: str) -> bool:
        now = self._clock()
        with self._lock:
            mine = [t for t in self._by_client.get(client, []) if now - t < 60]
            everyone = [t for t in self._all if now - t < 3600]
            if len(mine) >= self.per_minute or len(everyone) >= self.per_hour:
                self._by_client[client], self._all = mine, everyone
                return False
            mine.append(now)
            everyone.append(now)
            self._by_client[client], self._all = mine, everyone
            return True


class SupabaseAuth:
    """Checks a Supabase access token by asking Supabase who it belongs to.

    Uses only the project URL and the publishable key. Good answers are remembered for `ttl` seconds
    (keyed by a hash of the token, never the token itself) so one page of clicks is one lookup.
    """

    def __init__(self, url: Optional[str], key: Optional[str], transport: Transport = _urlopen,
                 ttl: float = 60.0, clock=time.monotonic):
        self._url = url.rstrip("/") if url else None
        self._key = key
        self._transport, self._ttl, self._clock = transport, ttl, clock
        self._seen = {}
        self._lock = threading.Lock()

    @property
    def configured(self) -> bool:
        return bool(self._url and self._key)

    def user_id(self, token: str) -> Optional[str]:
        """The Supabase user id for this token, or None when it is not valid. Raises OSError if Supabase is down."""
        if not self.configured or not token or len(token) > 4096:
            return None
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = self._clock()
        with self._lock:
            hit = self._seen.get(digest)
            if hit and now - hit[1] < self._ttl:
                return hit[0]
        request = urllib.request.Request(f"{self._url}/auth/v1/user", method="GET", headers={
            "apikey": self._key, "Authorization": f"Bearer {token}", "Accept": "application/json"})
        try:
            body = json.loads(self._transport(request))
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 401, 403):
                return None
            raise OSError("Supabase could not check the token") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise OSError("Supabase could not be reached") from None
        except ValueError:
            return None
        uid = body.get("id") if isinstance(body, dict) else None
        if not isinstance(uid, str) or not uid:
            return None
        with self._lock:
            self._seen = {k: v for k, v in self._seen.items() if now - v[1] < self._ttl}
            self._seen[digest] = (uid, now)
        return uid


def new_web_ref() -> str:
    """A reference for a typed complaint. Random, so restarts, parallel server instances and concurrent requests never repeat one."""
    return f"C-WEB-{datetime.now(IST):%Y%m%d%H%M%S}-{uuid.uuid4().hex[:12]}"


class IntakeService:
    """Validates a request and runs the Intake Agent. No sockets here, so tests call it directly."""

    def __init__(self, llm):
        self.llm = llm
        self._model_call = make_intake_model(llm) if llm is not None else None

    def handle(self, payload) -> tuple:
        if self._model_call is None:
            return 503, {"error": "No model is configured on this server, so intake cannot run."}
        if not isinstance(payload, dict) or not isinstance(payload.get("complaint"), str):
            return 400, {"error": "Send a JSON object with a text field named complaint."}
        text = payload["complaint"].strip()
        if not text:
            return 400, {"error": "The complaint is empty."}
        if len(text) > MAX_COMPLAINT:
            return 400, {"error": f"The complaint is longer than {MAX_COMPLAINT} characters."}
        hint = payload.get("language_hint", "auto")
        if hint not in LANGUAGES:
            hint = "auto"
        metadata = {"complaint_id": new_web_ref(),
                    "received_at": datetime.now(IST).replace(microsecond=0).isoformat(),
                    "language_hint": hint}
        started = time.monotonic()
        with failover.complaint(text):
            result = process_complaint(text, metadata, self._model_call)
        body = asdict(result)
        body.update(metadata=metadata, model=getattr(self.llm, "model", "mock"),
                    mock=bool(getattr(self.llm, "is_mock", False)),
                    seconds=round(time.monotonic() - started, 1))
        return 200, body


class ReplyService:
    """Drafts a customer reply, in the language of the complaint, with the Communication Agent. It never sends."""

    def __init__(self, llm):
        self.llm = llm

    def handle(self, payload) -> tuple:
        if self.llm is None:
            return 503, {"error": "No model is configured on this server, so the reply cannot be drafted."}
        if not isinstance(payload, dict) or not isinstance(payload.get("complaint"), str):
            return 400, {"error": "Send a JSON object with a text field named complaint."}
        text = payload["complaint"].strip()
        if not text:
            return 400, {"error": "The complaint is empty."}
        if len(text) > MAX_COMPLAINT:
            return 400, {"error": f"The complaint is longer than {MAX_COMPLAINT} characters."}
        language = payload.get("language")
        if not isinstance(language, str) or not language.strip() or len(language) > 40:
            language = "en"
        started = time.monotonic()
        # a free-text language name goes into the prompt, so only the listed ones count as a development case
        with failover.complaint(text, extra_ok=language.strip().lower() in LANGUAGES):
            draft = draft_reply(self.llm, text, language, ACKNOWLEDGEMENT_ONLY)
        return 200, {"text": draft.text, "language": draft.language, "flags": draft.flags, "sent": False,
                     "mock": bool(getattr(self.llm, "is_mock", False)), "model": getattr(self.llm, "model", "mock"),
                     "seconds": round(time.monotonic() - started, 1),
                     "note": "Acknowledgement only: the Decision Agent is not built, so no outcome, amount or cause is stated."}


class CaseService:
    """Runs a whole complaint through the pipeline: Intake, Evidence, rules, Decision, then a DRAFT reply."""

    def __init__(self, pipeline: Optional[Pipeline], store=None):
        self.pipeline = pipeline
        self.store = store          # optional RunStore: when set, every investigation is also saved in the database

    def handle(self, payload, who=None) -> tuple:
        if self.pipeline is None:
            return 503, {"error": "No model is configured on this server, so the case cannot be run."}
        if not isinstance(payload, dict) or not isinstance(payload.get("complaint"), str):
            return 400, {"error": "Send a JSON object with a text field named complaint."}
        text = payload["complaint"].strip()
        if not text:
            return 400, {"error": "The complaint is empty."}
        if len(text) > MAX_COMPLAINT:
            return 400, {"error": f"The complaint is longer than {MAX_COMPLAINT} characters."}
        hint = payload.get("language_hint", "auto")
        if hint not in LANGUAGES:
            hint = "auto"
        metadata = {"complaint_id": new_web_ref(),
                    "received_at": datetime.now(IST).replace(microsecond=0).isoformat(),
                    "language_hint": hint}
        source = "typed"
        ref = payload.get("complaint_id")
        if isinstance(ref, str) and DEV_REF.match(ref):      # an inbox case; the store checks the text matches the stored complaint
            metadata["complaint_id"], source = ref, "inbox"
        body = self.pipeline.run(text, metadata).to_dict()
        body.update(metadata=metadata, mock=body["is_mock"], saved=False, run_id=None)
        if self.store is not None:
            try:
                body["run_id"] = self.store.save_run(text, metadata, body, source, who)
                body["saved"] = True
            except StoreError as exc:
                body["save_error"] = str(exc)      # the answer is still shown; it just was not stored
        return 200, body


class CaseInbox:
    """The complaint queue: the synthetic complaints the agents work from, as a bank's inbox would hold them.

    Only complaint text and metadata are served, never the ground-truth labels. The 20 held-out complaints are left
    out unless the server is started with --include-heldout, because running them on screen is looking at them.
    """

    def __init__(self, directory: Path, include_heldout: bool = False):
        self.directory, self.include_heldout = Path(directory), include_heldout

    def _load(self, name: str, label: str) -> list:
        path = self.directory / f"complaints_{name}.json"
        if not path.is_file():
            return []
        out = []
        for c in json.loads(path.read_text(encoding="utf-8")).get("complaints", []):
            out.append({"id": c["complaint_id"], "set": label, "received_at": c.get("received_at"),
                        "language_hint": c.get("language_hint", "auto"), "text": c["text"]})
        return out

    def list(self) -> dict:
        items = self._load("dev", "dev")
        if self.include_heldout:
            items += self._load("eval", "held-out")
        return {"cases": items, "count": len(items), "heldout_included": self.include_heldout,
                "source": "data/cases (synthetic)"}


class OcrService:
    """Reads the text in an uploaded image. The text goes back to the officer to check; nothing is stored."""

    def __init__(self, reader):
        self.reader = reader

    def handle(self, payload) -> tuple:
        import base64
        import binascii
        if self.reader is None:
            return 503, {"error": "Image reading is not set up on this server (needs a Sarvam key)."}
        if not isinstance(payload, dict) or not isinstance(payload.get("image_base64"), str):
            return 400, {"error": "Send a JSON object with the image as base64 text in image_base64."}
        try:
            data = base64.b64decode(payload["image_base64"], validate=True)
        except (binascii.Error, ValueError):
            return 400, {"error": "The image is not valid base64."}
        if not data or len(data) > MAX_IMAGE_BYTES:
            return 400, {"error": f"The image must be between 1 byte and {MAX_IMAGE_BYTES // 1024 // 1024} MB."}
        hint = payload.get("language_hint", "en")
        try:
            out = self.reader.read(data, hint if isinstance(hint, str) else "en")
        except ValueError as exc:
            return 400, {"error": str(exc)}
        text = out["text"].strip()
        notes = ["Read by OCR: it can be wrong, especially for handwriting or a blurry photo. Check and correct it before use."]
        if len(text) > MAX_COMPLAINT:
            text, notes = text[:MAX_COMPLAINT], notes + [f"The text was cut to {MAX_COMPLAINT} characters."]
        if not text:
            notes.append("No text was found in the image.")
        return 200, {"text": text, "language_code": out["language_code"], "notes": notes, "mock": bool(self.reader.is_mock)}


def supabase_config_js(url: Optional[str], key: Optional[str]) -> str:
    """The script the page loads to learn the Supabase URL and publishable key. Never a secret key."""
    values = {}
    if key and (key.startswith("sb_secret_") or (key.count(".") == 2 and "service_role" in key)):
        key = None  # never hand a secret key to a browser
    if url and key:
        values = {"supabaseUrl": url, "supabaseKey": key}
    return "window.RESOLVEUPI_CONFIG = Object.assign(window.RESOLVEUPI_CONFIG || {}, " + json.dumps(values) + ");\n"


def make_handler(service: IntakeService, limiter: RateLimit, site: Path, auth: Optional[SupabaseAuth],
                 allow_origins=(), supabase=(None, None), replies: Optional[ReplyService] = None,
                 cases: Optional[CaseService] = None, ocr: Optional[OcrService] = None,
                 inbox: Optional[CaseInbox] = None, store: Optional[RunStore] = None,
                 decisions: Optional[OfficerDecisions] = None, roles: Optional[RoleGate] = None):
    """`auth` None means no sign-in check (local development only). Otherwise a bad or missing token is refused."""
    gate = threading.BoundedSemaphore(4)  # at most four model calls at once
    allowed = tuple(o.strip().rstrip("/") for o in allow_origins if o and o.strip() and o.strip() != "*")

    class Handler(BaseHTTPRequestHandler):
        server_version = "ResolveUPI"

        def log_message(self, *args):  # no access log: it would hold paths and client addresses
            pass

        def _cors(self):
            origin = (self.headers.get("Origin") or "").rstrip("/")
            self.send_header("Vary", "Origin")
            match = next((a for a in allowed if a == origin and a.isprintable()), None)   # send our own configured value, never the request's text
            if match:
                self.send_header("Access-Control-Allow-Origin", match)

        def _send(self, status: int, body: bytes, ctype: str, head: bool = False):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self._cors()
            self.end_headers()
            if not head:
                self.wfile.write(body)

        def _json(self, status: int, payload: dict):
            self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_OPTIONS(self):
            self.send_response(204)
            self._cors()
            if (self.headers.get("Origin") or "").rstrip("/") in allowed:
                self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "content-type, authorization")
                self.send_header("Access-Control-Max-Age", "600")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_HEAD(self):
            self._serve(head=True)

        def do_GET(self):
            self._serve(head=False)

        def _serve(self, head: bool):
            path = self.path.split("?", 1)[0]
            if path == "/api/health":
                return self._json(200, {"intake": service.llm is not None, "case": cases is not None and cases.pipeline is not None, "ocr": ocr is not None and ocr.reader is not None,
                                        "auth": "off" if auth is None else ("required" if auth.configured else "not_configured")})
            if path == "/api/cases":
                if inbox is None:
                    return self._json(404, {"error": "Not found."})
                _, refused = self._caller()
                if refused:
                    return self._json(*refused)
                return self._json(200, inbox.list())
            if path == "/api/me":
                # What the page may offer this user. The page only hides buttons; the database enforces the same rules.
                who, refused = self._caller(READERS)
                if refused:
                    return self._json(*refused)
                role = None
                if roles is not None and auth is not None:
                    try:
                        role = roles.role(self._token(), who)
                    except OSError:
                        return self._json(502, {"error": "The role check could not reach the database service."})
                return self._json(200, {"role": role, "can_resolve": role in RESOLVERS, "override_actions": list(ACTIONS) if role in RESOLVERS else []})
            if path == "/api/db-status":
                if store is None:
                    return self._json(404, {"error": "Database mode is off on this server."})
                _, refused = self._caller(("admin",))      # admins only: it says how the database connection fails
                if refused:
                    return self._json(*refused)
                return self._json(200, store.diagnose())
            if path == "/api/runs" or path.startswith("/api/runs/"):
                return self._runs(path)
            if path.startswith("/api/"):
                return self._json(404, {"error": "Not found."})
            if path == "/supabase-config.js":
                body = supabase_config_js(*supabase).encode("utf-8")
                return self._send(200, body, MIME[".js"], head)
            rel = "index.html" if path in ("", "/") else path.lstrip("/")
            target = (site / rel).resolve()
            if site.resolve() not in target.parents or not target.is_file():
                return self._json(404, {"error": "Not found."})
            ctype = MIME.get(target.suffix.lower(), "application/octet-stream")
            self._send(200, target.read_bytes(), ctype, head)

        def _drain(self):
            """Read a small unread request body before answering a refusal, so the client gets the answer and not a reset connection."""
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return
            if 0 < length <= MAX_BODY:
                self.rfile.read(length)

        def _token(self) -> str:
            header = self.headers.get("Authorization") or ""
            return header[7:].strip() if header.lower().startswith("bearer ") else ""

        def _runs(self, path: str):
            if store is None:
                return self._json(404, {"error": "Database mode is off on this server (start it with --db)."})
            who, refused = self._caller(READERS)
            if refused:
                return self._json(*refused)
            parts = path.strip("/").split("/")          # api runs [id [audit]]
            try:
                if len(parts) == 2:
                    return self._json(200, {"runs": store.list_runs()})
                if len(parts) == 3:
                    run = store.get_run(parts[2])
                    return self._json(200, run) if run else self._json(404, {"error": "No such investigation."})
                if len(parts) == 4 and parts[3] == "audit" and decisions is not None:
                    if auth is None:
                        return self._json(403, {"error": "The audit history is read as the signed-in officer; sign-in is off."})
                    return self._json(*decisions.audit(self._token(), parts[2]))
            except StoreError as exc:
                return self._json(502, {"error": str(exc)})
            return self._json(404, {"error": "Not found."})

        def _decide(self, run_id: str):
            who, refused = self._caller()
            if refused or auth is None or decisions is None or store is None:
                self._drain()
            if refused:
                return self._json(*refused)
            if auth is None or decisions is None or store is None:
                return self._json(403, {"error": "Recording a decision needs the database mode and a signed-in officer."})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = -1
            if length < 0 or length > MAX_BODY:
                return self._json(413, {"error": "The request is too large."})
            try:
                payload = json.loads(self.rfile.read(length) or b"null")
            except ValueError:
                return self._json(400, {"error": "The request is not valid JSON."})
            status, body = decisions.record(self._token(), who, run_id, payload)
            if status == 201:
                try:
                    store.audit("officer", who, "officer_decision_" + payload["decision"], run_id,
                                {"override_action": payload.get("override_action"), "reply_edited": bool(payload.get("final_reply_text")),
                                 "justification": payload.get("notes") if payload["decision"] == "overridden" else None})
                    body["audited"] = True
                except StoreError:
                    body["audited"] = False
            self._json(status, body)

        def _caller(self, allowed=STAFF):
            """(who, None) when the request may go on, else (None, (status, body)).

            With a role gate (database mode, public deployments) the signed-in user must also be an ACTIVE member of staff."""
            who, refused = self._signed_in()
            if refused or roles is None or auth is None:
                return who, refused
            try:
                role = roles.role(self._token(), who)
            except OSError:
                return None, (502, {"error": "The role check could not reach the database service."})
            if role not in allowed:
                return None, (403, {"error": "Your account is not an active officer on this system. Ask an admin to activate your profile."})
            return who, None

        def _signed_in(self):
            if auth is None:
                return self.client_address[0], None
            if not auth.configured:
                return None, (503, {"error": "Sign-in is not configured on this server, so the intake service is off."})
            header = self.headers.get("Authorization") or ""
            token = header[7:].strip() if header.lower().startswith("bearer ") else ""
            if not token:
                return None, (401, {"error": "Sign in first."})
            try:
                uid = auth.user_id(token)
            except OSError:
                return None, (502, {"error": "The sign-in service could not be reached."})
            if uid is None:
                return None, (401, {"error": "Your sign-in has expired or is not valid. Sign in again."})
            return uid, None

        def do_POST(self):
            with budget.start():              # one time budget for sign-in, models, bank lookups and saving
                self._post()

        def _post(self):
            route = self.path.split("?", 1)[0]
            parts = route.strip("/").split("/")
            if len(parts) == 4 and parts[:2] == ["api", "runs"] and parts[3] == "decision":
                return self._decide(parts[2])
            handler = {"/api/intake": service.handle,
                       "/api/draft-reply": (replies or ReplyService(service.llm)).handle,
                       "/api/case": (cases or CaseService(None)).handle,
                       "/api/ocr": (ocr or OcrService(None)).handle}.get(route)
            if handler is None:
                return self._json(404, {"error": "Not found."})
            who, refused = self._caller()  # before the model or the database is touched, so strangers cost nothing
            if refused:
                self._drain()
                return self._json(*refused)
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = -1
            if length < 0 or length > (MAX_OCR_BODY if route == "/api/ocr" else MAX_BODY):
                return self._json(413, {"error": "The request is too large."})
            try:
                payload = json.loads(self.rfile.read(length) or b"null")
            except ValueError:
                return self._json(400, {"error": "The request is not valid JSON."})
            if not limiter.allow(who):
                return self._json(429, {"error": "Too many requests. Wait a minute and try again."})
            if not gate.acquire(timeout=5):
                return self._json(503, {"error": "The intake agent is busy. Try again shortly."})
            try:
                status, body = handler(payload, who) if route == "/api/case" else handler(payload)
            except LLMError:
                status, body = 502, {"error": "The language model could not be reached."}
            finally:
                gate.release()
            self._json(status, body)

    return Handler


def build_llm(use_sarvam: bool):
    """Sarvam over HTTPS when asked or configured; otherwise None, so intake answers 503 instead of a fake result."""
    config = load_config()
    if use_sarvam or config.provider == "sarvam":
        return failover.make_llm(config)
    # Gemini's free tier must not receive typed complaints: only the gated fallback (failover.py) may reach it here.
    if config.provider == "openai" and "googleapis.com" in (config.compat_base_url or "").lower():
        return None
    try:
        llm = get_llm(config)
    except LLMError:
        return None
    return None if getattr(llm, "is_mock", False) else llm


class Server(ThreadingHTTPServer):
    # On Windows SO_REUSEADDR lets a second server bind the same port and silently share requests with the first.
    allow_reuse_address = os.name != "nt"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--sarvam", action="store_true", help="use Sarvam (key from SARVAM_API_KEY in .env)")
    ap.add_argument("--allow-origin", default="", help="origin(s) allowed to call /api from another site (comma separated)")
    ap.add_argument("--mock", action="store_true", help="run /api/case with scripted stand-in models (no model key needed; plumbing demo only)")
    ap.add_argument("--include-heldout", action="store_true", help="also list the 20 held-out complaints in the inbox (running them counts as looking at them)")
    ap.add_argument("--db", action="store_true", help="save every investigation in the Supabase database (needs psycopg and RESOLVEUPI_BACKEND_DSN in .env); without it the JSON-only demo runs")
    ap.add_argument("--no-auth", action="store_true", help="skip the Supabase sign-in check (local development only)")
    args = ap.parse_args(argv)
    if args.no_auth and args.host not in LOOPBACK:
        ap.error("--no-auth is only allowed with --host 127.0.0.1")
    config = load_config()
    llm = build_llm(args.sarvam)
    auth = None if args.no_auth else SupabaseAuth(config.supabase_url, config.supabase_key)
    env_file = ROOT / ".env"
    settings = parse_env_text(env_file.read_text(encoding="utf-8")) if env_file.is_file() else {}
    settings.update(os.environ)
    try:
        banking = make_banking(settings)
    except ValueError as exc:
        ap.error(str(exc))
    if args.mock:
        pipeline = Pipeline(ScriptedIntakeModel(), ScriptedDecisionModel(), ScriptedReplyModel(), banking)
    else:
        pipeline = Pipeline(make_intake_model(llm), llm, llm, banking) if llm is not None else None
    reader = ScriptedOCR() if args.mock else (SarvamVisionOCR(config.sarvam_api_key) if config.sarvam_api_key else None)
    store = None
    if args.db:
        from .store import load_dsn
        try:
            store = RunStore(load_dsn())
            store.list_runs(1)                       # fail now, not in front of an audience
        except StoreError as exc:
            ap.error(f"--db: {exc}")
    decisions = OfficerDecisions(config.supabase_url, config.supabase_key) if store else None
    roles = RoleGate(config.supabase_url, config.supabase_key) if store and auth is not None else None   # database mode: only active staff
    handler = make_handler(IntakeService(llm), RateLimit(), SITE, auth,
                           [o for o in args.allow_origin.split(",") if o],
                           (config.supabase_url, config.supabase_key), ReplyService(llm), CaseService(pipeline, store=store), OcrService(reader),
                           CaseInbox(ROOT / "data" / "cases", args.include_heldout), store, decisions, roles)
    server = Server((args.host, args.port), handler)
    print(f"site and /api/intake on http://{args.host}:{args.port}/  (Ctrl+C to stop)")
    print("model:", getattr(llm, "model", "none (intake will answer 503)"))
    if getattr(banking, "mode", None) == "http":
        print("banking records: SIMULATED bank API over HTTP" + ("" if banking.configured else " (NOT configured: every lookup will be unavailable)"))
    else:
        print("banking records: local JSON files (no network calls)")
    print("database:", "ON (investigations are saved; only ACTIVE officer profiles may use the API; decisions need a signed-in officer)" if store else "off (JSON-only demo mode)")
    if args.mock:
        print("MOCK: /api/case runs scripted stand-in models; results prove the plumbing, not model quality.")
    print("sign-in check:", "OFF (--no-auth, local only)" if auth is None else
          ("on" if auth.configured else "NOT configured: /api/intake will answer 503 (set the two NEXT_PUBLIC_SUPABASE_* values in .env)"))
    if args.host not in LOOPBACK:
        print("WARNING: listening on a non-local address; anyone on the network can reach the site.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
