"""Settings from a local .env file and the environment, using only the standard library.

The API key is read here and nowhere else. It is never printed: repr hides it.
Mock mode is the default, so nothing calls the API unless MOCK_LLM=0 is set on purpose.
"""
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from urllib.parse import urlsplit

DEFAULT_MODEL = "claude-haiku-5-5"  # ADR 0003: Haiku first, switch by changing CLAUDE_MODEL
DEFAULT_SARVAM_MODEL = "sarvam-105b"  # Sarvam chat model, for Indian-language replies
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"  # second provider; check availability with tools/check_gemini_model.py
ROOT = Path(__file__).resolve().parents[2]
_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


def parse_env_text(text: str) -> dict:
    """Parse KEY=VALUE lines. Blank lines and # comments are skipped; matching quotes are removed."""
    values = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def _project_origin(url: str) -> str:
    """The project URL without any path. The Supabase quickstart shows .../rest/v1/, but every caller adds its own path."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}" if parts.scheme and parts.netloc else url


@dataclass(frozen=True)
class Config:
    model: str = DEFAULT_MODEL
    mock_llm: bool = True
    api_key: Optional[str] = field(default=None, repr=False)
    provider: str = "claude"  # "claude", "sarvam" or "openai" (any OpenAI-compatible service)
    compat_base_url: Optional[str] = None
    compat_model: Optional[str] = None
    compat_api_key: Optional[str] = field(default=None, repr=False)
    sarvam_model: str = DEFAULT_SARVAM_MODEL
    sarvam_api_key: Optional[str] = field(default=None, repr=False)
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = field(default=None, repr=False)  # publishable key
    llm_fallback: str = "off"  # "off" or "gemini": the second provider behind Sarvam (failover.py)
    gemini_model: str = DEFAULT_GEMINI_MODEL
    gemini_api_key: Optional[str] = field(default=None, repr=False)
    llm_primary_timeout: float = 20.0    # seconds; used only when there is a second provider
    llm_secondary_timeout: float = 15.0


def load_config(env_path: Optional[Path] = None, environ: Optional[dict] = None) -> Config:
    """Environment variables override .env; a missing .env file is fine."""
    path = Path(env_path) if env_path is not None else ROOT / ".env"
    values = parse_env_text(path.read_text(encoding="utf-8")) if path.is_file() else {}
    values.update(os.environ if environ is None else environ)
    flag = values.get("MOCK_LLM", "1").strip().lower()
    if flag not in _TRUE | _FALSE:
        raise ValueError(f"MOCK_LLM must be 1 or 0, got {flag!r}")
    key = values.get("ANTHROPIC_API_KEY", "").strip()
    if key in ("", "your-api-key-here"):  # the placeholder from .env.example is not a key
        key = None
    sarvam_key = values.get("SARVAM_API_KEY", "").strip()
    if sarvam_key in ("", "your-sarvam-key-here"):
        sarvam_key = None
    supabase_url = _project_origin(values.get("NEXT_PUBLIC_SUPABASE_URL", "").strip()) or None
    supabase_key = values.get("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY", "").strip()
    if supabase_key in ("", "your-supabase-publishable-key-here"):
        supabase_key = None
    provider = values.get("LLM_PROVIDER", "claude").strip().lower() or "claude"
    if provider not in ("claude", "sarvam", "openai"):
        raise ValueError(f"LLM_PROVIDER must be claude, sarvam or openai, got {provider!r}")
    compat_key = values.get("OPENAI_COMPAT_API_KEY", "").strip()
    if compat_key in ("", "your-key-here"):
        compat_key = None
    fallback = values.get("LLM_FALLBACK", "").strip().lower() or "off"
    if fallback not in ("off", "gemini"):
        raise ValueError(f"LLM_FALLBACK must be off or gemini, got {fallback!r}")
    gemini_key = values.get("GEMINI_API_KEY", "").strip()
    if gemini_key in ("", "your-gemini-key-here"):
        gemini_key = None

    def seconds(name: str, default: float) -> float:
        try:
            return min(45.0, max(3.0, float(values.get(name, "").strip() or default)))
        except ValueError:
            return default

    return Config(
        llm_fallback=fallback,
        gemini_model=values.get("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL,
        gemini_api_key=gemini_key,
        llm_primary_timeout=seconds("LLM_PRIMARY_TIMEOUT_SECONDS", 20.0),
        llm_secondary_timeout=seconds("LLM_SECONDARY_TIMEOUT_SECONDS", 15.0),
        model=values.get("CLAUDE_MODEL", "").strip() or DEFAULT_MODEL,
        mock_llm=flag in _TRUE,
        api_key=key,
        provider=provider,
        compat_base_url=values.get("OPENAI_COMPAT_BASE_URL", "").strip() or None,
        compat_model=values.get("OPENAI_COMPAT_MODEL", "").strip() or None,
        compat_api_key=compat_key,
        sarvam_model=values.get("SARVAM_MODEL", "").strip() or DEFAULT_SARVAM_MODEL,
        sarvam_api_key=sarvam_key,
        supabase_url=supabase_url,
        supabase_key=supabase_key,
    )
