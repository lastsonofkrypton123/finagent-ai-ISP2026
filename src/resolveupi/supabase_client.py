"""Minimal Supabase (PostgREST) client using only the standard library (ADR 0002).

Settings come from config.py (.env). The publishable key is meant for clients and is
limited by Row Level Security on the Supabase side; it is still kept out of git and repr.
Only reads are offered here. Nothing in this module moves money or changes a case.
"""
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Optional

from .config import Config, load_config

Transport = Callable[[urllib.request.Request], bytes]


class SupabaseError(Exception):
    pass


def _urlopen(request: urllib.request.Request) -> bytes:
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


class SupabaseClient:
    def __init__(self, url: str, key: str, transport: Transport = _urlopen):
        self._url = url.rstrip("/")
        self._key = key
        self._transport = transport

    def __repr__(self):
        return f"SupabaseClient(url={self._url!r}, key=***)"

    def select(self, table: str, columns: str = "*", filters: Optional[dict] = None,
               limit: Optional[int] = None) -> list:
        """Read rows. filters maps a column to a PostgREST filter such as {"id": "eq.1"}."""
        params = {"select": columns, **(filters or {})}
        if limit is not None:
            params["limit"] = str(limit)
        url = f"{self._url}/rest/v1/{urllib.parse.quote(table, safe='')}?{urllib.parse.urlencode(params)}"
        request = urllib.request.Request(url, method="GET", headers={
            "apikey": self._key,
            "Authorization": f"Bearer {self._key}",
            "Accept": "application/json",
        })
        try:
            return json.loads(self._transport(request))
        except urllib.error.HTTPError as exc:
            raise SupabaseError(f"Supabase returned HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise SupabaseError(f"Supabase request failed: {exc}") from exc
        except ValueError as exc:
            raise SupabaseError("Supabase returned a reply that is not JSON") from exc


def get_supabase(config: Optional[Config] = None, transport: Transport = _urlopen) -> SupabaseClient:
    cfg = config or load_config()
    if not cfg.supabase_url or not cfg.supabase_key:
        raise SupabaseError("Supabase is not configured: set the two NEXT_PUBLIC_SUPABASE_* values in .env")
    return SupabaseClient(cfg.supabase_url, cfg.supabase_key, transport)
