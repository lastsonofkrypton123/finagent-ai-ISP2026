"""Vercel entry point. All /api/* routes and /supabase-config.js are rewritten here (see vercel.json).

Vercel finds a Python function by reading this file for a class literally named `handler` that subclasses
BaseHTTPRequestHandler; a handler assigned dynamically (`handler = build_handler()`) is not detected. So the class is declared
here, and the real request handling (the same code the local server runs, built by resolveupi.serverless) is attached to it.
"""
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from resolveupi.serverless import build_handler  # noqa: E402

_impl = build_handler()


class handler(BaseHTTPRequestHandler):
    server_version = "ResolveUPI"


for _cls in reversed(_impl.__mro__):
    if _cls in (BaseHTTPRequestHandler, object) or _cls.__module__.startswith(("http.", "socketserver")):
        continue
    for _name, _value in vars(_cls).items():
        if not _name.startswith("__"):
            setattr(handler, _name, _value)
