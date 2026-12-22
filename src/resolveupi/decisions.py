"""Officer decisions and audit history, written and read AS THE SIGNED-IN OFFICER through Supabase's REST interface.

The backend database login deliberately cannot write officer decisions or read the audit log (ADR 0010). So the officer's own
access token is used, and the database's row-level security decides: only an active officer, senior officer or admin may record
a decision, only as themselves, only an admin or senior officer may override, and only auditors and admins may read the audit log.
Nothing here moves money or sends a message: the decision is a record, and the reply stays a draft.
"""
import hashlib
import json
import threading
import time
import urllib.error
import urllib.request
from typing import Optional

from .store import UUID_RE

KINDS = ("approved", "rejected_escalate", "overridden")
MIN_REASON = 10      # characters of written justification an override needs (the database checks it too)
# Everything that does not count as writing: all characters str.isspace() accepts, plus the invisible ones it does not
# (zero-width space and joiners, word joiner, Mongolian vowel separator, byte order mark). The database uses the same set.
BLANK = ("\t\n\x0b\x0c\r\x1c\x1d\x1e\x1f \x85\xa0\u1680\u180e\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a"
         "\u200b\u200c\u200d\u2028\u2029\u202f\u205f\u2060\u3000\ufeff")


def _urlopen(request: urllib.request.Request) -> bytes:
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read()


class OfficerDecisions:
    def __init__(self, url: Optional[str], key: Optional[str], transport=_urlopen):
        self._url = url.rstrip("/") if url else None
        self._key, self._transport = key, transport

    @property
    def configured(self) -> bool:
        return bool(self._url and self._key)

    def _call(self, method: str, path: str, token: str, body=None, extra=None):
        headers = {"apikey": self._key, "Authorization": f"Bearer {token}", "Accept": "application/json",
                   "Content-Type": "application/json", **(extra or {})}
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(self._url + path, data=data, method=method, headers=headers)
        return json.loads(self._transport(request) or b"null")

    def record(self, token: str, officer_id: str, run_id: str, payload) -> tuple:
        """(status, body). Validates the shape; the database enforces who may do what."""
        if not self.configured:
            return 503, {"error": "Sign-in is not configured on this server, so decisions cannot be recorded."}
        if not UUID_RE.match(run_id or ""):
            return 400, {"error": "Not a valid investigation id."}
        if not isinstance(payload, dict) or payload.get("decision") not in KINDS:
            return 400, {"error": "decision must be one of: " + ", ".join(KINDS)}
        checklist = payload.get("checklist")
        if not (isinstance(checklist, list) and len(checklist) == 3 and all(isinstance(x, bool) for x in checklist)):
            return 400, {"error": "checklist must be three true/false answers."}
        if payload["decision"] != "rejected_escalate" and checklist != [True, True, True]:
            return 400, {"error": "Approving or overriding needs all three checks ticked."}
        override = payload.get("override_action")
        if (payload["decision"] == "overridden") != bool(override):
            return 400, {"error": "An override needs an action; the other decisions must not carry one."}
        if override is not None and not isinstance(override, str):
            return 400, {"error": "override_action must be text."}
        if payload["decision"] == "overridden":
            reason = payload.get("notes")
            if not isinstance(reason, str) or len(reason.strip(BLANK)) < MIN_REASON:
                return 400, {"error": f"An override needs a written justification of at least {MIN_REASON} characters."}
        text = payload.get("final_reply_text")
        notes = payload.get("notes")
        for name, value in (("final_reply_text", text), ("notes", notes)):
            if value is not None and (not isinstance(value, str) or len(value) > 2000):
                return 400, {"error": f"{name} must be text of at most 2000 characters."}
        row = {"run_id": run_id, "officer_id": officer_id, "decision": payload["decision"], "checklist": checklist,
               "final_reply_text": text, "override_action": override, "notes": notes}
        try:
            saved = self._call("POST", "/rest/v1/officer_decisions", token, row, {"Prefer": "return=representation"})
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = json.loads(exc.read() or b"{}").get("code", "")
            except ValueError:
                pass
            if exc.code in (401, 403) or detail == "42501":
                return 403, {"error": "Your role may not record this decision. Any officer can refer a case to a senior officer; only a senior officer or admin can approve an escalated case or override a recommendation."}
            if detail in ("23514", "23503", "22P02"):
                return 409, {"error": "The database refused this decision (no recommendation on that run, or an unknown action)."}
            return 502, {"error": "The decision could not be saved."}
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return 502, {"error": "The database service could not be reached."}
        rec = saved[0] if isinstance(saved, list) and saved else {}
        return 201, {"saved": True, "decision": rec}

    def audit(self, token: str, run_id: str) -> tuple:
        """The audit history for one investigation. The database shows rows only to auditors and admins."""
        if not self.configured:
            return 503, {"error": "Sign-in is not configured on this server."}
        if not UUID_RE.match(run_id or ""):
            return 400, {"error": "Not a valid investigation id."}
        try:
            rows = self._call("GET", f"/rest/v1/audit_log?run_id=eq.{run_id}&order=at.asc&select=at,actor_kind,actor_id,action,details", token)
        except urllib.error.HTTPError as exc:
            return (403 if exc.code in (401, 403) else 502), {"error": "The audit history could not be read."}
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return 502, {"error": "The database service could not be reached."}
        return 200, {"entries": rows if isinstance(rows, list) else [],
                     "note": "Auditors and admins see every audit entry. Officers see entries they made or entries on cases they decided; none were found."}


STAFF = ("officer", "senior_officer", "admin")
RESOLVERS = ("senior_officer", "admin")      # may approve an escalated case and may override (the database enforces the same)
READERS = STAFF + ("auditor",)


class RoleGate:
    """Is this signed-in user an ACTIVE member of staff here, and in which role?

    Asks Supabase as the user (their own token, so row-level security lets them read only their own profile). A sign-up is
    not staff: without an active officer profile the answer is None and the API refuses. Good answers are remembered briefly.
    """

    def __init__(self, url: Optional[str], key: Optional[str], transport=_urlopen, ttl: float = 60.0, clock=time.monotonic):
        self._api = OfficerDecisions(url, key, transport)
        self._ttl, self._clock, self._seen, self._lock = ttl, clock, {}, threading.Lock()

    def role(self, token: str, uid: str) -> Optional[str]:
        """The active role, or None (no profile, inactive). Raises OSError when Supabase cannot be asked."""
        if not self._api.configured or not UUID_RE.match(uid or ""):
            return None
        digest, now = hashlib.sha256(token.encode("utf-8")).hexdigest(), self._clock()
        with self._lock:
            hit = self._seen.get(digest)
            if hit and now - hit[1] < self._ttl:
                return hit[0]
        try:
            rows = self._api._call("GET", f"/rest/v1/officer_profiles?id=eq.{uid}&select=role,active", token)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                return None
            raise OSError("profile lookup failed") from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise OSError("profile lookup failed") from None
        role = rows[0]["role"] if isinstance(rows, list) and rows and rows[0].get("active") is True else None
        with self._lock:
            self._seen = {k: v for k, v in self._seen.items() if now - v[1] < self._ttl}
            self._seen[digest] = (role, now)
        return role
