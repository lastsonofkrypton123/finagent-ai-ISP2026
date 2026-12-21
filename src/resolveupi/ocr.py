"""OCR for the Intake step: read the text in a screenshot or photo of a complaint or UPI receipt.

Uses Sarvam Vision through its Document AI "parse" job (standard library only, no SDK): submit the image,
poll the job, read the text blocks. The result is only text for an officer to check and correct; it is never
trusted as a fact and goes through the Intake Agent's quote checks like any typed complaint. Synthetic or
invented images only. Reads of handwriting or low-quality photos can be wrong: the confidence is not claimed.
"""
import html
import json
import re
import time
import urllib.error
import urllib.request
import uuid
from typing import Callable, Optional

from .llm import LLMError, _urlopen

BASE = "https://api.sarvam.ai/doc-ai/v1/job"
TERMINAL = {"completed", "partially_completed", "failed", "rejected"}
DONE = {"completed", "partially_completed"}
MAX_IMAGE_BYTES = 2 * 1024 * 1024
MAX_TEXT = 2000
POLL_SECONDS = 2.0
MAX_WAIT_SECONDS = 90.0

# Document AI language codes (docs.sarvam.ai, languages page). Anything else is read as English.
LANGUAGE_CODES = {"en": "en-IN", "hi": "hi-IN", "gu": "gu-IN", "bn": "bn-IN", "ta": "ta-IN", "te": "te-IN",
                  "kn": "kn-IN", "ml": "ml-IN", "mr": "mr-IN", "pa": "pa-IN", "or": "od-IN"}


_TAG = re.compile(r"<[^>]+>")


def plain(text: str) -> str:
    """Text without HTML tags, in case the service returns markup inside a block."""
    return html.unescape(_TAG.sub(" ", text)).strip()


def sniff_image(data: bytes) -> Optional[tuple]:
    """(file extension, MIME type) from the first bytes, so a file name or a claimed type is never believed."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png", "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg", "image/jpeg"
    return None


def _multipart(fields: dict, file_name: str, mime: str, data: bytes) -> tuple:
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{file_name}"\r\n'
                 f"Content-Type: {mime}\r\n\r\n".encode() + data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class SarvamVisionOCR:
    is_mock = False

    def __init__(self, api_key: Optional[str], transport: Callable = _urlopen, sleep: Callable = time.sleep,
                 poll_seconds: float = POLL_SECONDS, max_wait: float = MAX_WAIT_SECONDS):
        self._key = api_key
        self._transport = transport
        self._sleep = sleep
        self._poll = poll_seconds
        self._max_wait = max_wait

    def _call(self, url: str, data: Optional[bytes] = None, content_type: Optional[str] = None) -> dict:
        headers = {"api-subscription-key": self._key or "added-by-proxy"}
        if content_type:
            headers["content-type"] = content_type
        request = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET", headers=headers)
        try:
            return json.loads(self._transport(request))
        except urllib.error.HTTPError as exc:
            raise LLMError(f"Sarvam Document AI returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LLMError(f"Sarvam Document AI call failed: {type(exc).__name__}") from None
        except ValueError:
            raise LLMError("Sarvam Document AI sent a reply that is not JSON") from None

    def read(self, image: bytes, language_hint: str = "en") -> dict:
        """Returns {"text", "language_code", "pages"}; raises LLMError when the service fails."""
        kind = sniff_image(image)
        if kind is None:
            raise ValueError("only PNG and JPEG images are accepted")
        code = LANGUAGE_CODES.get(language_hint, "en-IN")
        body, content_type = _multipart({"language": code, "output_format": "json"}, "complaint." + kind[0], kind[1], image)
        try:
            job = self._call(BASE + "/parse", body, content_type)
        except LLMError as exc:
            if "HTTP 404" not in str(exc) and "HTTP 405" not in str(exc):
                raise
            # The Sarvam playground (19 Dec 2026) submits to /digitise with two extra fields; the docs say /parse.
            body, content_type = _multipart({"language": code, "output_format": "json", "content_type": "printed",
                                             "auto_orient": "true"}, "complaint." + kind[0], kind[1], image)
            job = self._call(BASE + "/digitise", body, content_type)
        job_id = job.get("job_id")
        if not isinstance(job_id, str) or not job_id.replace("-", "").isalnum():
            raise LLMError("Sarvam Document AI did not return a job id")
        waited = 0.0
        while True:
            status = self._call(f"{BASE}/{job_id}/status").get("status")
            if status in TERMINAL:
                break
            if waited >= self._max_wait:
                raise LLMError("Sarvam Document AI took too long")
            self._sleep(self._poll)
            waited += self._poll
        if status not in DONE:
            raise LLMError(f"Sarvam Document AI job {status}")
        result = self._call(f"{BASE}/{job_id}/results")
        blocks = []
        try:
            for doc in result["documents"]:
                for page in doc["pages"]:
                    blocks += [b["text"] for b in sorted(page["blocks"], key=lambda b: b.get("reading_order", 0))
                               if isinstance(b.get("text"), str)]
        except (KeyError, TypeError, AttributeError):
            raise LLMError("Sarvam Document AI sent results in an unexpected shape") from None
        return {"text": "\n".join(p for p in (plain(t) for t in blocks) if p), "language_code": code, "pages": 1}


class ScriptedOCR:
    """Mock mode: cannot read pixels, so it returns a fixed invented complaint. Plumbing only."""
    is_mock = True
    TEXT = ("Maine 24 Nov ko Rs 12,000 ka UPI payment kiya, payment fail ho gaya lekin paisa account se kat gaya. "
            "Reference TXN2026DEV0001. Please check karo.")

    def read(self, image: bytes, language_hint: str = "en") -> dict:
        if sniff_image(image) is None:
            raise ValueError("only PNG and JPEG images are accepted")
        return {"text": self.TEXT, "language_code": "hi-IN", "pages": 1}
