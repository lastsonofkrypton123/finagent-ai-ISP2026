"""The same API for a serverless host (Vercel): one request handler built from environment variables.

It is a thin adapter: the agents, Evidence, rule engine, store and decisions are the ones the local server uses. Differences,
all on the safe side: the Supabase sign-in check can never be switched off, mock models and the held-out complaints are never
served, the database is used only when RESOLVEUPI_BACKEND_DSN is set, and the site's pages are served by the host's static hosting
(this handler is only for /api/* and /supabase-config.js, which the host rewrites to it as `?__p=<original path>`).
Settings come from the host's environment variables, never from files. Limits: the per-client rate limit is kept in memory, so on a
serverless host each warm instance counts separately (the request size limits and the four-at-once cap still apply).
"""
import os
from urllib.parse import parse_qs, urlsplit

from .agents.intake_model import make_intake_model
from .bank_client import make_banking
from .config import ROOT, load_config
from .decisions import OfficerDecisions, RoleGate
from .failover import make_llm
from .ocr import SarvamVisionOCR
from .orchestrator import Pipeline
from .store import RunStore, load_dsn
from .web import (CaseInbox, CaseService, IntakeService, OcrService, RateLimit, ReplyService, SupabaseAuth, make_handler)


def build_handler(environ=None):
    environ = dict(os.environ if environ is None else environ)
    config = load_config(env_path=ROOT / "no-such.env", environ=environ)       # environment only: no .env file is read
    # The second provider is on a free tier for controlled synthetic testing only, so production never uses it for now.
    production = environ.get("VERCEL_ENV") == "production"
    llm = make_llm(config, allow_fallback=not production) if config.sarvam_api_key else None
    auth = SupabaseAuth(config.supabase_url, config.supabase_key)             # never None: fails closed with 503 if not configured
    banking = make_banking(environ, default_mode="http")                      # deployed: the banking API unless "local" is set on purpose
    pipeline = Pipeline(make_intake_model(llm), llm, llm, banking) if llm is not None else None
    dsn = load_dsn(environ, env_path=ROOT / "no-such.env")
    store = RunStore(dsn) if dsn else None
    decisions = OfficerDecisions(config.supabase_url, config.supabase_key) if store else None
    roles = RoleGate(config.supabase_url, config.supabase_key)                 # public deployment: only active staff, always
    reader = SarvamVisionOCR(config.sarvam_api_key) if config.sarvam_api_key else None
    base = make_handler(IntakeService(llm), RateLimit(), ROOT / "website", auth, [], (config.supabase_url, config.supabase_key),
                        ReplyService(llm), CaseService(pipeline, store=store), OcrService(reader),
                        CaseInbox(ROOT / "data" / "cases", False), store, decisions, roles)

    class Handler(base):   # methods avoid zero-argument super(): api/index.py copies them onto the class Vercel detects
        def _restore_path(self):
            query = parse_qs(urlsplit(self.path).query)
            original = (query.get("__p") or [""])[0]
            # only the two route families this adapter serves; anything else is a 404 from the base handler
            self.path = original if original.startswith("/api/") or original == "/supabase-config.js" else "/api/not-found"

        def do_GET(self): self._restore_path(); base.do_GET(self)
        def do_HEAD(self): self._restore_path(); base.do_HEAD(self)
        def do_POST(self): self._restore_path(); base.do_POST(self)
        def do_OPTIONS(self): self._restore_path(); base.do_OPTIONS(self)

    return Handler
