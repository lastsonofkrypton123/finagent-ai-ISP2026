"""First Sarvam chat call. Reads SARVAM_API_KEY from the environment or .env."""
import os
from pathlib import Path

from sarvamai import SarvamAI

env = Path(__file__).resolve().parent.parent / ".env"
if env.exists():
    for line in env.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
resp = client.chat.completions(
    model="sarvam-105b",
    messages=[{"role": "user", "content": "In one sentence of Hindi, tell a customer their failed UPI payment is under review."}],
)
print(resp.choices[0].message.content)
