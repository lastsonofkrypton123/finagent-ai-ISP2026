"""Vercel entry point. All /api/* routes and /supabase-config.js are rewritten here (see vercel.json)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from resolveupi.serverless import build_handler  # noqa: E402

handler = build_handler()
