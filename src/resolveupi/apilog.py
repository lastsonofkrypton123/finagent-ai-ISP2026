"""A per-investigation list of the API calls that were made, for the activity panel and the audit trail.

The orchestrator opens a `capture()`; the model clients and the Evidence module add one entry per call. Entries hold
no headers, keys, request bodies or prompts. `transport` says what really happened: "network", "loopback" (a real HTTP
request to this computer), "test_stub" (no network), "local_file" (a JSON file was read) or "not_sent".
"""
import time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from typing import Optional

_calls: ContextVar[Optional[list]] = ContextVar("api_calls", default=None)
_status: ContextVar[Optional[int]] = ContextVar("http_status", default=None)
_tags: ContextVar[dict] = ContextVar("llm_tags", default={})     # agent, provider, model, role, fallback_reason


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


@contextmanager
def capture():
    calls: list = []
    token = _calls.set(calls)
    try:
        yield calls
    finally:
        _calls.reset(token)


def record(entry: dict) -> None:
    calls = _calls.get()
    if calls is not None:
        calls.append({**entry, **_tags.get()} if entry.get("kind") == "llm" else entry)


def tags() -> dict:
    return _tags.get()


@contextmanager
def tag(**values):
    """Add these fields to every model call recorded inside the block."""
    token = _tags.set({**_tags.get(), **values})
    try:
        yield
    finally:
        _tags.reset(token)


def amend_last(**values) -> None:
    calls = _calls.get()
    if calls and calls[-1].get("kind") == "llm":
        calls[-1].update({k: v for k, v in values.items() if v})


def note_status(status: int) -> None:
    """A real transport reports the HTTP status of the answer it just read."""
    _status.set(status)


def timed_llm_call(system: str, request, transport, real: bool) -> bytes:
    """Send one model request and record its status and latency. Errors pass through unchanged."""
    _status.set(None)
    at, started, status, outcome = now(), time.perf_counter(), None, "error"
    try:
        raw = transport(request)
        status, outcome = _status.get(), "success"
        return raw
    except Exception as exc:
        status = getattr(exc, "code", None)
        outcome = "http_error" if status else type(exc).__name__
        raise
    finally:
        record({"kind": "llm", "system": system, "method": request.get_method(), "path": request.selector,
                "status": status, "outcome": outcome, "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "at": at, "transport": "network" if real else "test_stub", "response": None})
