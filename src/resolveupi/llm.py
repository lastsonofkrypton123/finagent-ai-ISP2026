"""One place that talks to a language model: the real Claude API or a mock.

Both architectures use the same client, so the comparison measures design, not model.
Callers get a client with `complete(system, user) -> str` and an `is_mock` flag; the
Intake agent reads that flag so mock results stay out of evaluation.
"""
import json
import urllib.error
import urllib.request
from typing import Callable, Optional

from . import apilog
from .config import Config, load_config

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
Transport = Callable[[urllib.request.Request], bytes]


class LLMError(Exception):
    """A model call failed. The message never contains the API key.

    `kind` says what went wrong (failover.py decides on it): timeout, network, server, rate_limit, auth, request,
    bad_response, token_limit, blocked or unavailable."""

    def __init__(self, message: str, kind: Optional[str] = None, status: Optional[int] = None,
                 retry_after: Optional[float] = None):
        super().__init__(message)
        self.kind, self.status, self.retry_after = kind, status, retry_after


def _http_kind(code: int) -> str:
    if code == 429:
        return "rate_limit"
    if code == 408:
        return "timeout"
    if code in (401, 402, 403):
        return "auth"
    return "server" if code >= 500 else "request"


def _retry_after(exc) -> Optional[float]:
    try:
        return float(exc.headers.get("Retry-After"))
    except (AttributeError, TypeError, ValueError):
        return None


def _network_kind(exc) -> str:
    return "timeout" if isinstance(exc, TimeoutError) or isinstance(getattr(exc, "reason", None), TimeoutError) else "network"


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
        apilog.note_status(response.status)
        return response.read()


_urlopen.is_network = True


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
            payload = json.loads(apilog.timed_llm_call("Claude API", request, self._transport, getattr(self._transport, "is_network", False)))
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


class SarvamLLM:
    """Sarvam chat (sarvamai SDK), mainly for replies in Indian languages. Same interface as ClaudeLLM."""
    is_mock = False

    def __init__(self, api_key: str, model: str, client=None):
        if client is None:
            from sarvamai import SarvamAI  # imported here so mock mode needs no SDK
            client = SarvamAI(api_subscription_key=api_key)
        self._client = client
        self.model = model
        self.usage = {"input_tokens": 0, "output_tokens": 0}

    def __repr__(self):
        return f"SarvamLLM(model={self.model!r})"

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        try:
            resp = self._client.chat.completions(
                model=self.model, max_tokens=max_tokens,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            )
            used = getattr(resp, "usage", None)
            if used is not None:
                self.usage["input_tokens"] += getattr(used, "prompt_tokens", 0) or 0
                self.usage["output_tokens"] += getattr(used, "completion_tokens", 0) or 0
            return resp.choices[0].message.content or ""
        except Exception as exc:  # never echo SDK messages, which could include request details
            raise LLMError(f"Sarvam API call failed: {type(exc).__name__}") from None


SARVAM_URL = "https://api.sarvam.ai/v1/chat/completions"


class SarvamHTTP:
    """Sarvam chat over plain HTTPS (standard library only, no SDK). Same interface as ClaudeLLM.

    api_key may be None where a proxy adds the key to requests to api.sarvam.ai.
    """
    is_mock = False
    provider = "sarvam"

    def __init__(self, api_key: Optional[str], model: str, transport: Transport = _urlopen,
                 reasoning_effort: Optional[str] = "low"):
        self._api_key = api_key
        self.model = model
        self._transport = transport
        self._effort = reasoning_effort  # Sarvam's own setting; "low" keeps thinking short
        self.usage = {"input_tokens": 0, "output_tokens": 0}

    def __repr__(self):
        return f"SarvamHTTP(model={self.model!r})"

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        fields = {
            "model": self.model, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        if self._effort:
            fields["reasoning_effort"] = self._effort
        body = json.dumps(fields).encode("utf-8")
        request = urllib.request.Request(SARVAM_URL, data=body, method="POST", headers={
            "content-type": "application/json",
            "api-subscription-key": self._api_key or "added-by-proxy",
        })
        try:
            payload = json.loads(apilog.timed_llm_call("Sarvam API", request, self._transport, getattr(self._transport, "is_network", False)))
            text = payload["choices"][0]["message"].get("content")
            used = payload.get("usage") or {}
            self.usage["input_tokens"] += used.get("prompt_tokens") if isinstance(used.get("prompt_tokens"), int) else 0
            self.usage["output_tokens"] += used.get("completion_tokens") if isinstance(used.get("completion_tokens"), int) else 0
        except urllib.error.HTTPError as exc:
            raise LLMError(f"Sarvam API returned HTTP {exc.code}", _http_kind(exc.code), exc.code, _retry_after(exc)) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LLMError(f"Sarvam API call failed: {type(exc).__name__}", _network_kind(exc)) from None
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise LLMError("Sarvam API returned an unexpected response", "bad_response") from None
        if not text:  # a reasoning model that ran out of tokens thinking returns no answer text
            raise LLMError("Sarvam API returned no answer text (token limit reached while thinking)", "token_limit")
        return text


class OpenAICompatLLM:
    """Any service that speaks the OpenAI chat-completions format (Google Gemini, Groq, OpenRouter, a local Ollama...).

    Standard library only. Same interface as ClaudeLLM. Free tiers of these services have rate limits and may use
    prompts for training: send only synthetic data.
    """
    is_mock = False

    def __init__(self, base_url: str, api_key: Optional[str], model: str, transport: Transport = _urlopen,
                 provider: str = "openai", label: str = "OpenAI-compatible API", reasoning_effort: Optional[str] = None):
        self.provider, self._label, self._effort = provider, label, reasoning_effort
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._key = api_key
        self.model = model
        self._transport = transport
        self.usage = {"input_tokens": 0, "output_tokens": 0}

    def __repr__(self):
        return f"OpenAICompatLLM(model={self.model!r})"

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        fields = {"model": self.model, "max_tokens": max_tokens, "temperature": 0,
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if self._effort:
            fields["reasoning_effort"] = self._effort
        body = json.dumps(fields).encode("utf-8")
        headers = {"content-type": "application/json"}
        if self._key:
            headers["authorization"] = "Bearer " + self._key
        request = urllib.request.Request(self._url, data=body, method="POST", headers=headers)
        try:
            payload = json.loads(apilog.timed_llm_call(self._label, request, self._transport, getattr(self._transport, "is_network", False)))
            text = payload["choices"][0]["message"].get("content")
            finish = payload["choices"][0].get("finish_reason")
            used = payload.get("usage") or {}
            self.usage["input_tokens"] += used.get("prompt_tokens") if isinstance(used.get("prompt_tokens"), int) else 0
            self.usage["output_tokens"] += used.get("completion_tokens") if isinstance(used.get("completion_tokens"), int) else 0
        except urllib.error.HTTPError as exc:
            detail = ""
            try:   # the service's own reason (rate limit, bad model name); it never contains our key
                err = json.loads(exc.read())
                err = err[0] if isinstance(err, list) and err else err
                message = (err.get("error") or {}).get("message") if isinstance(err.get("error"), dict) else err.get("message")
                detail = f": {message[:160]}" if isinstance(message, str) else ""
            except (ValueError, AttributeError, OSError):
                pass
            raise LLMError(f"Chat API returned HTTP {exc.code}{detail}", _http_kind(exc.code), exc.code, _retry_after(exc)) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LLMError(f"Chat API call failed: {type(exc).__name__}", _network_kind(exc)) from None
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise LLMError("Chat API returned an unexpected response", "bad_response") from None
        if not isinstance(text, str) or not text:
            if finish == "content_filter":
                raise LLMError("Chat API blocked the content and returned no answer text", "blocked")
            if finish == "length":
                raise LLMError("Chat API returned no answer text (token limit reached)", "token_limit")
            raise LLMError("Chat API returned no answer text", "bad_response")
        return text


def get_llm(config: Optional[Config] = None, mock_responses: Optional[dict] = None):
    """Mock client in mock mode; otherwise the real client, which needs a key."""
    config = config or load_config()
    if config.mock_llm:
        return MockLLM(mock_responses)
    if config.provider == "openai":
        if not config.compat_base_url or not config.compat_model:
            raise LLMError("LLM_PROVIDER=openai needs OPENAI_COMPAT_BASE_URL and OPENAI_COMPAT_MODEL (see .env.example)")
        return OpenAICompatLLM(config.compat_base_url, config.compat_api_key, config.compat_model)
    if config.provider == "sarvam":
        if not config.sarvam_api_key:
            raise LLMError("LLM_PROVIDER=sarvam but no SARVAM_API_KEY is set (see .env.example)")
        return SarvamLLM(config.sarvam_api_key, config.sarvam_model)
    if not config.api_key:
        raise LLMError("MOCK_LLM=0 but no ANTHROPIC_API_KEY is set (see .env.example)")
    return ClaudeLLM(config.api_key, config.model)
