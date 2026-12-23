"""Is the configured Gemini model really available to your key? Sends one short, invented message.

    python tools/check_gemini_model.py          # needs GEMINI_API_KEY in .env or the environment

The key is sent only to Google, in a header, and is never printed. Free tier: synthetic text only.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from resolveupi.config import load_config  # noqa: E402
from resolveupi.failover import GEMINI_URL, bounded_urlopen  # noqa: E402
from resolveupi.llm import LLMError, OpenAICompatLLM  # noqa: E402


def main() -> int:
    config = load_config()
    if not config.gemini_api_key:
        print("GEMINI_API_KEY is not set, so availability was not checked.")
        return 2
    request = urllib.request.Request(f"{GEMINI_URL}/models", headers={"authorization": "Bearer " + config.gemini_api_key})
    try:
        ids = [m.get("id", "").split("/")[-1] for m in json.loads(bounded_urlopen(request)).get("data", [])]
    except urllib.error.HTTPError as exc:
        print(f"Listing models failed: HTTP {exc.code}")
        return 1
    except (OSError, ValueError, AttributeError) as exc:
        print(f"Listing models failed: {type(exc).__name__}")
        return 1
    print(f"{config.gemini_model}: {'listed' if config.gemini_model in ids else 'NOT listed'} for this key")
    llm = OpenAICompatLLM(GEMINI_URL, config.gemini_api_key, config.gemini_model, transport=bounded_urlopen,
                          provider="gemini", label="Gemini API", reasoning_effort="low")
    started = time.monotonic()
    try:
        reply = llm.complete("Reply with a JSON object only.", 'Return {"ok": true}. This is an invented test.', max_tokens=1024)
    except LLMError as exc:
        print(f"Test call failed: {exc}")
        return 1
    print(f"Test call answered in {time.monotonic() - started:.1f} s, {len(reply)} characters, tokens {llm.usage}")
    return 0 if config.gemini_model in ids else 1


if __name__ == "__main__":
    sys.exit(main())
