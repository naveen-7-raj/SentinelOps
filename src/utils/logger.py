"""Structured Python logging with correlation IDs and sensitive-data redaction."""

from __future__ import annotations

import contextvars
import logging
import re
import sys

from src.utils.config import get_settings

request_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

_SENSITIVE_PATTERN = re.compile(
    r"(?i)(password|secret|token|api_key|authorization)\s*[:=]\s*\S+"
)


def redact_sensitive(message: str) -> str:
    """Mask potential secrets or credentials in log messages."""
    return _SENSITIVE_PATTERN.sub(r"\1=[REDACTED]", message)


class RequestContextFilter(logging.Filter):
    """Inject request_id from contextvars and redact sensitive tokens."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_ctx.get()
        if isinstance(record.msg, str):
            record.msg = redact_sensitive(record.msg)
        return True


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger with timestamp, severity, and request_id."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        settings = get_settings()
        level = getattr(logging, settings.log_level, logging.INFO)
        logger.setLevel(level)

        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | req_id=%(request_id)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.addFilter(RequestContextFilter())
        logger.propagate = False
    return logger
