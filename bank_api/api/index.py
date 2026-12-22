"""SIMULATED Mock Banking API: core banking, UPI switch and NPCI status lookups over synthetic DEVELOPMENT records.

NOT a real bank, UPI switch or NPCI service. Read only: GET only, one record by reference, no list, no writes.
Deployed on its own (this folder is its whole project), so it can hold nothing but bank_api/data.json, which
tools/build_bank_snapshot.py generates from the development records only. Standard library only.

    BANK_API_KEY=... python bank_api/api/index.py --port 8001
"""
import hmac
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

NOTICE = "Simulated service with synthetic data. Not a real bank, UPI switch or NPCI."
ROUTES = {"core_banking": re.compile(r"/v1/core-banking/transactions/([^/]+)"),
          "upi_switch": re.compile(r"/v1/upi-switch/transactions/([^/]+)"),
          "npci_status": re.compile(r"/v1/npci/status/([^/]+)")}
REFERENCE = re.compile(r"TXN[0-9]{4}[A-Z]{3}[0-9]{4}")
_payload = json.loads((Path(__file__).resolve().parents[1] / "data.json").read_text(encoding="utf-8"))
RECORDS = {system: {r["txn_ref"]: r for r in _payload[system]} for system in ROUTES}


class handler(BaseHTTPRequestHandler):          # Vercel looks for a class with this name
    server_version = "SimulatedBank"
    sys_version = ""

    def log_message(self, *args):               # no access log
        pass

    def _send(self, status: int, payload: dict, head: bool = False):
        body = json.dumps({**payload, "simulated": True, "notice": NOTICE}).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if status == 401:
            self.send_header("WWW-Authenticate", "Bearer")
        if status == 405:
            self.send_header("Allow", "GET")
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def _path(self) -> str:
        url = urlsplit(self.path)
        rewritten = parse_qs(url.query).get("__p")          # set by the rewrite in vercel.json
        return rewritten[0] if rewritten else url.path

    def do_GET(self):
        path = self._path()
        if path == "/health":
            return self._send(200, {"status": "ok"})
        key = os.environ.get("BANK_API_KEY", "").strip()
        if len(key) < 24:
            return self._send(503, {"code": "not_configured"})   # fail closed: no key, no data
        given = (self.headers.get("Authorization") or "").encode("utf-8", "replace")
        if not hmac.compare_digest(given, ("Bearer " + key).encode("utf-8")):
            return self._send(401, {"code": "unauthorised"})
        for system, route in ROUTES.items():
            match = route.fullmatch(path)
            if match:
                ref = match.group(1)
                if not REFERENCE.fullmatch(ref):
                    return self._send(400, {"code": "invalid_reference", "system": system})
                record = RECORDS[system].get(ref)
                if record is None:
                    return self._send(404, {"code": "record_not_found", "system": system})
                return self._send(200, {"system": system, "record": record})
        return self._send(404, {"code": "unknown_route"})

    def _refuse(self):
        self._send(405, {"code": "method_not_allowed"}, head=self.command == "HEAD")

    do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = _refuse


if __name__ == "__main__":
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8001
    print(f"SIMULATED bank API on http://127.0.0.1:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
