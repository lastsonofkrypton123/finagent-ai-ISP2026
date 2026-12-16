"""One place that talks to a language model: the real Claude API or a mock.

Both architectures use the same client, so the comparison measures design, not model.
Callers get a client with `complete(system, user) -> str` and an `is_mock` flag; the
Intake agent reads that flag so mock results stay out of evaluation.
"""
import json
import urllib.error
import urllib.request
from typing import Callable, Optional

from .config import Config, load_config

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
Transport = Callable[[urllib.request.Request], bytes]


class LLMError(Exception):
    """A model call failed. The message never contains the API key."""


class MockLLM:
    """Canned responses, no network. `responses` maps a substring of the user text to a reply."""
    is_mock = True

    def __init__(self, responses: Optional[dict] = None, default: str = "{}"):
        self.responses = responses or {}
        self.default = default
        self.calls = []

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        self.calls.append((system, user))
        for needle, reply in self.responses.items():
            if needle in user:
                return reply
        return self.default


def _urlopen(request: urllib.request.Request) -> bytes:
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


class ClaudeLLM:
    is_mock = False

    def __init__(self, api_key: str, model: str, transport: Transport = _urlopen):
        self._api_key = api_key
        self.model = model
        self._transport = transport
        self.usage = {"input_tokens": 0, "output_tokens": 0}  # running total for this client

    def __repr__(self):
        return f"ClaudeLLM(model={self.model!r})"

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        body = json.dumps({
            "model": self.model, "max_tokens": max_tokens, "system": system,
            "messages": [{"role": "user", "content": user}],
        }).encode("utf-8")
        request = urllib.request.Request(API_URL, data=body, method="POST", headers={
            "content-type": "application/json",
            "x-api-key": self._api_key,
            "anthropic-version": API_VERSION,
        })
        try:
            payload = json.loads(self._transport(request))
            text = "".join(b["text"] for b in payload["content"] if b.get("type") == "text")
            used = payload.get("usage") or {}
            for key in self.usage:
                self.usage[key] += used.get(key) if isinstance(used.get(key), int) else 0
            return text
        except urllib.error.HTTPError as exc:
            raise LLMError(f"Claude API returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LLMError(f"Claude API call failed: {type(exc).__name__}") from None
        except (ValueError, KeyError, TypeError):
            raise LLMError("Claude API returned an unexpected response") from None


def get_llm(config: Optional[Config] = None, mock_responses: Optional[dict] = None):
    """Mock client in mock mode; otherwise the real client, which needs a key."""
    config = config or load_config()
    if config.mock_llm:
        return MockLLM(mock_responses)
    if not config.api_key:
        raise LLMError("MOCK_LLM=0 but no ANTHROPIC_API_KEY is set (see .env.example)")
    return ClaudeLLM(config.api_key, config.model)
