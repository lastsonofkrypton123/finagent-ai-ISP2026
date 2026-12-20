"""Serve the website in website/ on your own computer so you can open it in Chrome.

Standard library only. Run from the repository root:

    python tools/serve_website.py            # http://localhost:8000
    python tools/serve_website.py --port 8080
    python tools/serve_website.py --host 0.0.0.0   # also reachable from a phone on the same Wi-Fi

It adds /supabase-config.js on the fly from your local .env (NEXT_PUBLIC_SUPABASE_URL and
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY, or the same names in the environment), so the keys are never
stored in website/. The publishable key is meant for browsers; the secret/service-role key must
never be used here, and this script refuses to serve a key that looks like one.
"""
import argparse
import json
import sys
import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from resolveupi.config import load_config  # noqa: E402

SITE = ROOT / "website"


def supabase_config_js() -> str:
    cfg = load_config()
    values = {}
    key = cfg.supabase_key or ""
    if key.startswith("sb_secret_") or key.count(".") == 2 and "service_role" in key:
        key = ""  # never hand a secret key to a browser
        print("Refusing to serve a secret/service-role key to the browser. Use the publishable key.")
    if cfg.supabase_url and key:
        values = {"supabaseUrl": cfg.supabase_url, "supabaseKey": key}
    return "window.RESOLVEUPI_CONFIG = Object.assign(window.RESOLVEUPI_CONFIG || {}, " + json.dumps(values) + ");\n"


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] == "/supabase-config.js":
            body = supabase_config_js().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):  # keep the console quiet
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-open", action="store_true", help="do not open a browser window")
    args = parser.parse_args()
    cfg = load_config()
    configured = bool(cfg.supabase_url and cfg.supabase_key)
    server = ThreadingHTTPServer((args.host, args.port), partial(Handler, directory=str(SITE)))
    url = f"http://localhost:{args.port}/"
    print(f"ResolveUPI AI website: {url}   (Ctrl+C to stop)")
    print("Sign-in:", "Supabase URL and publishable key found" if configured
          else "NOT configured: add NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY to .env")
    if not args.no_open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
