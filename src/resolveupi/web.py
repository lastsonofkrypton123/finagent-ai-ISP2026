"""A small web server: serves the site in site/ and runs the Intake Agent on a posted complaint.

    python3 -m resolveupi.web --sarvam            # model: Sarvam, key from .env (SARVAM_API_KEY)
    python3 -m resolveupi.web --sarvam --port 8000

POST /api/intake {"complaint": "...", "language_hint": "en|hi|gu|hinglish"} returns what process_complaint
returns. Nothing is stored and complaint text is never logged. Synthetic complaints only. The agent
extracts a claim; it decides, sends and moves nothing. Standard library only.
"""
import argparse
import json
import mimetypes
import threading
import time
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional

from .agents.intake import process_complaint
from .agents.intake_model import make_intake_model
from .config import ROOT, load_config
from .llm import LLMError, SarvamHTTP

SITE = ROOT / "site"
MAX_BODY = 16 * 1024
MAX_COMPLAINT = 2000
LANGUAGES = ("en", "hi", "gu", "hinglish")
IST = timezone(timedelta(hours=5, minutes=30))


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


class IntakeService:
    """Validates a request and runs the Intake Agent. No sockets here, so tests call it directly."""

    def __init__(self, llm, counter_start: int = 1):
        self.llm = llm
        self._model_call = make_intake_model(llm) if llm is not None else None
        self._n = counter_start
        self._lock = threading.Lock()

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
        hint = payload.get("language_hint", "en")
        if hint not in LANGUAGES:
            hint = "en"
        with self._lock:
            number, self._n = self._n, self._n + 1
        metadata = {"complaint_id": f"C-WEB-{number:04d}",
                    "received_at": datetime.now(IST).replace(microsecond=0).isoformat(),
                    "language_hint": hint}
        started = time.monotonic()
        result = process_complaint(text, metadata, self._model_call)
        body = asdict(result)
        body.update(metadata=metadata, model=getattr(self.llm, "model", "mock"),
                    seconds=round(time.monotonic() - started, 1))
        return 200, body


def make_handler(service: IntakeService, limiter: RateLimit, site: Path, allow_origin: Optional[str] = None):
    gate = threading.BoundedSemaphore(4)  # at most four model calls at once

    class Handler(BaseHTTPRequestHandler):
        server_version = "ResolveUPI"

        def log_message(self, *args):  # no access log: it would hold paths and client addresses
            pass

        def _send(self, status: int, body: bytes, ctype: str):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if allow_origin:
                self.send_header("Access-Control-Allow-Origin", allow_origin)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, payload: dict):
            self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_OPTIONS(self):
            self.send_response(204)
            if allow_origin:
                self.send_header("Access-Control-Allow-Origin", allow_origin)
                self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "content-type")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/api/health":
                return self._json(200, {"intake": service.llm is not None,
                                        "model": getattr(service.llm, "model", None)})
            if path.startswith("/api/"):
                return self._json(404, {"error": "Not found."})
            rel = "index.html" if path in ("", "/") else path.lstrip("/")
            target = (site / rel).resolve()
            if site.resolve() not in target.parents or not target.is_file():
                return self._json(404, {"error": "Not found."})
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                ctype += "; charset=utf-8"
            self._send(200, target.read_bytes(), ctype)

        def do_POST(self):
            if self.path.split("?", 1)[0] != "/api/intake":
                return self._json(404, {"error": "Not found."})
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
            if not limiter.allow(self.client_address[0]):
                return self._json(429, {"error": "Too many requests. Wait a minute and try again."})
            if not gate.acquire(timeout=5):
                return self._json(503, {"error": "The intake agent is busy. Try again shortly."})
            try:
                status, body = service.handle(payload)
            except LLMError:
                status, body = 502, {"error": "The language model could not be reached."}
            finally:
                gate.release()
            self._json(status, body)

    return Handler


def build_llm(use_sarvam: bool):
    """Sarvam over HTTPS when asked, else whatever .env configures; None when nothing real is set up."""
    config = load_config()
    if use_sarvam or config.provider == "sarvam":
        return SarvamHTTP(config.sarvam_api_key, config.sarvam_model)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--sarvam", action="store_true", help="use Sarvam (key from SARVAM_API_KEY, or added by a proxy)")
    ap.add_argument("--allow-origin", default=None, help="let a site on this origin call /api (CORS)")
    args = ap.parse_args(argv)
    llm = build_llm(args.sarvam)
    handler = make_handler(IntakeService(llm), RateLimit(), SITE, args.allow_origin)
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"site and /api/intake on http://{args.host}:{args.port}/  model: {getattr(llm, 'model', 'none (intake will answer 503)')}")
    server.serve_forever()


if __name__ == "__main__":
    main()
