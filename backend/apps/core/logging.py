"""Structured JSON logging with correlation IDs and secret/PII redaction."""

import contextvars
import json
import logging
import re
from datetime import UTC, datetime

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

_REDACTED = "[REDACTED]"
_KEYED = re.compile(
    r"""(?ix)
    (?P<key>["']?(?:password|passwd|secret|token|authorization|api[_-]?key|cookie|
                    pcm_access|pcm_refresh|otp|cvv|card[_-]?number|account[_-]?number|
                    ifsc|pan|gstin|csrfmiddlewaretoken)["']?\s*[:=]\s*)
    (?P<val>"[^"]*"|'[^']*'|[^\s,;&}]+)
    """
)
_OTHER_PATTERNS = [
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/-]+=*"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),  # email addresses
    re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),  # JWTs
]


def redact(text: str) -> str:
    for pattern in _OTHER_PATTERNS:
        text = pattern.sub(_REDACTED, text)
    return _KEYED.sub(lambda m: f"{m.group('key')}{_REDACTED}", text)


class RequestIDFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


class RedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact(record.getMessage())
        record.args = None
        return True


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
        }
        if record.exc_info:
            payload["exception"] = redact(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)
