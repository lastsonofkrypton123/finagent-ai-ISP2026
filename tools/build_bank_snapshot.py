"""Write bank_api/data.json from the DEVELOPMENT mock records only. Held-out records and labels never go in.

    python tools/build_bank_snapshot.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.load_dev_data import COLUMNS, read_dev_data  # noqa: E402  (the same DEV-only filter as the database import)

TARGET = ROOT / "bank_api" / "data.json"


def snapshot() -> str:
    data = read_dev_data(ROOT)
    out = {"synthetic": True, "dataset": "development only", **{system: data[system] for system in COLUMNS}}
    return json.dumps(out, indent=1) + "\n"


if __name__ == "__main__":
    TARGET.write_text(snapshot(), encoding="utf-8", newline="\n")
    print("wrote", TARGET.relative_to(ROOT), {s: len(v) for s, v in json.loads(snapshot()).items() if isinstance(v, list)})
