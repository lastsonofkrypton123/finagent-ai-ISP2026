"""Start the ResolveUPI AI website and the Intake API on your own computer.

Run from the repository root (the package lives in src/ and is not installed, so use this script):

    python tools/run_web.py                  # http://127.0.0.1:8000, model and sign-in from .env
    python tools/run_web.py --sarvam --port 8080
    python tools/run_web.py --no-auth        # local development only: skips the Supabase sign-in check

All options are described in src/resolveupi/web.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from resolveupi.web import main  # noqa: E402

if __name__ == "__main__":
    main()
