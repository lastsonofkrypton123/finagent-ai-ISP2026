"""HTTP client for the SIMULATED Mock Banking API (bank_api/). Not a real bank or NPCI connection.

Same `lookup` / `all_systems` shape as `MockBanking`, so Evidence does not change. The three requests are independent
and run at the same time. Rules that matter:
- only the API's own `record_not_found` answer means "missing". Everything else that is not a valid record (no key,
  refused key, timeout, redirect, 5xx, a bare 404, a malformed or mismatched body) is "unavailable", so a person decides.
- there is no fallback to the local JSON files, and no retry.
Standard library only.
"""
import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Callable, Optional
from urllib.parse import urlsplit

from . import apilog, budget
from .lookup import (INVALID_REFERENCE, MISSING, REF_PATTERN, SOURCE_IDS, SUCCESS, SYSTEMS, UNAVAILABLE,
                     LookupResult, MockBanking)

PATHS = {"core_banking": "/v1/core-banking/transactions/{txn_ref}",
         "upi_switch": "/v1/upi-switch/transactions/{txn_ref}",
         "npci_status": "/v1/npci/status/{txn_ref}"}
LOOPBACK = ("127.0.0.1", "::1", "localhost")
MAX_BYTES = 64 * 1024
DEFAULT_TIMEOUT = 3.0

_STR, _NUM, _WHEN, _OPT, _OPT_WHEN = "text", "amount", "timestamp", "optional text", "optional timestamp"
_STATUS = ("SUCCESS", "FAILURE", "PENDING")
FIELDS = {
    "core_banking": {"account_ref": _STR, "customer_ref": _STR, "debit_amount": _NUM, "currency": _STR,
                     "debit_timestamp": _WHEN, "debit_status": _STR, "reversal_status": ("NONE", "REVERSED"),
                     "reversal_timestamp": _OPT_WHEN},
    "upi_switch": {"rrn": _STR, "amount": _NUM, "currency": _STR, "initiated_at": _WHEN, "payer_vpa": _STR,
                   "payee_vpa": _STR, "status": _STATUS, "response_code": _OPT},
    "npci_status": {"rrn": _STR, "npci_status": _STATUS, "settlement_status": ("SETTLED", "NOT_SETTLED", "REVERSED"),
                    "settlement_date": _OPT_WHEN, "last_updated": _WHEN},
}
MASKED = ("account_ref", "customer_ref", "payer_vpa", "payee_vpa", "rrn")   # identifiers, hidden in the activity panel

# What the officer is told. Never the response body: it is untrusted and may echo something sensitive.
ERRORS = {"not_configured": "the banking API address or key is not set", "auth_failed": "the banking API refused the key",
          "timeout": "the banking API did not answer in time", "connection_error": "the banking API could not be reached",
          "http_error": "the banking API returned an error", "malformed_response": "the banking API sent an unusable answer"}


def _is(value, kind) -> bool:
    if isinstance(kind, tuple):
        return value in kind
    if kind in (_OPT, _OPT_WHEN) and value is None:
        return True
    if kind == _NUM:
        return type(value) in (int, float) and value >= 0
    if not isinstance(value, str) or not value or len(value) > 200:
        return False
    if kind in (_WHEN, _OPT_WHEN):
        try:
            datetime.fromisoformat(value)
        except ValueError:
            return False
    return True


def validate_body(body, system: str, txn_ref: str) -> Optional[dict]:
    """The record from a 200 answer, with only the known fields, or None when anything is off."""
    if not isinstance(body, dict) or body.get("system") != system or not isinstance(body.get("record"), dict):
        return None
    record = body["record"]
    if record.get("txn_ref") != txn_ref or record.get("source_id") != SOURCE_IDS[system]:
        return None
    if not _is(record.get("evidence_id"), _STR):
        return None
    if any(name not in record or not _is(record[name], kind) for name, kind in FIELDS[system].items()):
        return None
    return {name: record[name] for name in ("txn_ref", *FIELDS[system], "source_id", "evidence_id")}


def mask(record: dict) -> dict:
    return {k: ("***" + str(v)[-4:] if k in MASKED else v) for k, v in record.items()}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):          # a redirect could carry the key somewhere else
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def http_get(request: urllib.request.Request, timeout: float) -> tuple:
    """(status, body bytes). The body is capped and read under one overall deadline."""
    deadline = time.monotonic() + timeout
    with _OPENER.open(request, timeout=timeout) as response:
        chunks, size = [], 0
        while size <= MAX_BYTES:
            chunk = response.read1(8192)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            if time.monotonic() > deadline:
                raise TimeoutError
        return response.status, b"".join(chunks)


def _usable(base_url: Optional[str]) -> bool:
    try:
        url = urlsplit(base_url or "")
        url.port                                 # raises on a bad port
    except ValueError:
        return False
    secure = url.scheme == "https" or (url.scheme == "http" and url.hostname in LOOPBACK)
    return bool(secure and url.hostname and not url.username and not url.query and not url.fragment)


class HttpBanking:
    mode = "http"

    def __init__(self, base_url: Optional[str], api_key: Optional[str], timeout: float = DEFAULT_TIMEOUT,
                 transport: Callable = http_get, clock: Callable[[], str] = apilog.now):
        self._base = (base_url or "").rstrip("/")
        self._key = api_key
        self.timeout = timeout
        self._transport, self._clock = transport, clock
        self.configured = _usable(self._base) and bool(api_key) and api_key.isascii() and api_key.isprintable()

    def __repr__(self):
        return f"HttpBanking(configured={self.configured})"

    def _transport_name(self) -> str:
        if self._transport is not http_get:
            return "test_stub"
        return "loopback" if urlsplit(self._base).hostname in LOOPBACK else "network"

    def lookup(self, system: str, txn_ref: str, timeout: Optional[float] = None) -> LookupResult:
        if system not in SYSTEMS:
            raise ValueError(f"unknown system {system!r}")
        at = self._clock()
        call = {"kind": "rest", "system": system, "method": "GET", "path": PATHS[system], "status": None,
                "outcome": None, "latency_ms": None, "at": at, "transport": "not_sent", "response": None}

        def result(status, outcome, record=None, message=""):
            call["outcome"] = outcome
            return LookupResult(system, str(txn_ref), status, at, SOURCE_IDS[system], record,
                                record["evidence_id"] if record else None, message, call)

        def failed(kind):
            return result(UNAVAILABLE, kind, message=ERRORS[kind])

        if not isinstance(txn_ref, str) or not REF_PATTERN.fullmatch(txn_ref) or not txn_ref.isascii():
            return result(INVALID_REFERENCE, "invalid_reference", message="reference is not in the expected format")
        if not self.configured:
            return failed("not_configured")

        request = urllib.request.Request(self._base + PATHS[system].format(txn_ref=txn_ref), method="GET", headers={
            "Authorization": "Bearer " + self._key, "Accept": "application/json", "User-Agent": "ResolveUPI-evidence"})
        call["transport"] = self._transport_name()
        started = time.perf_counter()
        try:
            status, raw = self._transport(request, timeout or budget.clamp(self.timeout, 0.5))
        except urllib.error.HTTPError as exc:
            status = exc.code
            try:
                raw = exc.read(MAX_BYTES + 1) if exc.fp else b""
            except Exception:
                raw = b""
        except TimeoutError:
            return failed("timeout")
        except urllib.error.URLError as exc:
            return failed("timeout" if isinstance(exc.reason, TimeoutError) else "connection_error")
        except Exception:                        # any other transport fault is a failed source, never a crash
            return failed("connection_error")
        finally:
            call["latency_ms"] = round((time.perf_counter() - started) * 1000, 1)
        call["status"] = status

        body = None
        if len(raw) <= MAX_BYTES:
            try:
                body = json.loads(raw)
            except (ValueError, RecursionError):
                pass
        if status == 200:
            record = validate_body(body, system, txn_ref)
            if record is None:
                return failed("malformed_response")
            call["response"] = {"record": mask(record)}
            return result(SUCCESS, "success", record)
        if status == 404 and isinstance(body, dict) and body.get("code") == "record_not_found" and body.get("system") == system:
            call["response"] = {"code": "record_not_found"}
            return result(MISSING, "record_not_found", message=f"no record for this reference in {system}")
        return failed("auth_failed" if status in (401, 403) else "http_error")

    def all_systems(self, txn_ref: str) -> dict:
        """The three independent lookups at the same time: the wait is the slowest one, not the sum."""
        timeout = budget.clamp(self.timeout, 0.5)          # read here: worker threads do not see the request's budget
        with ThreadPoolExecutor(max_workers=len(SYSTEMS)) as pool:
            futures = {system: pool.submit(self.lookup, system, txn_ref, timeout) for system in SYSTEMS}
            return {system: future.result() for system, future in futures.items()}


def make_banking(environ: Optional[dict] = None, default_mode: Optional[str] = None):
    """The banking source chosen by BANK_API_MODE ("http" or "local"). Without it: `default_mode`, else "http" when
    BANK_API_URL is set and "local" when not. In http mode a missing setting makes every lookup unavailable."""
    env = os.environ if environ is None else environ
    value = lambda name: (env.get(name) or "").strip()
    url = value("BANK_API_URL")
    mode = value("BANK_API_MODE").lower() or default_mode or ("http" if url else "local")
    if mode == "local":
        return MockBanking()
    if mode != "http":
        raise ValueError(f"BANK_API_MODE must be http or local, got {mode!r}")
    try:
        timeout = min(10.0, max(0.5, float(value("BANK_API_TIMEOUT_SECONDS") or DEFAULT_TIMEOUT)))
    except ValueError:
        timeout = DEFAULT_TIMEOUT
    return HttpBanking(url, value("BANK_API_KEY"), timeout)
