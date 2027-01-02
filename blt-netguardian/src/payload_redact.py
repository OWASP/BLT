"""Redact sensitive keys from finding payload snippets for API/UI."""

from __future__ import annotations

import re
from typing import Any

# Spelled with underscores; _ - . space and camelCase spellings all match (see is_sensitive_key).
REDACT_KEYS = frozenset({
    "password",
    "passwd",
    "passphrase",
    "secret",
    "token",
    "api_key",
    "access_key",
    "authorization",
    "private_key",
    "credential",
})

_COMPACT_KEYS = tuple(k.replace("_", "") for k in REDACT_KEYS)


def is_sensitive_key(key: Any) -> bool:
    """True when a key name contains a sensitive word, e.g. access_token, api-key, clientSecret."""
    compact = re.sub(r"[^a-z0-9]", "", str(key).lower())
    return any(word in compact for word in _COMPACT_KEYS)


def redact_value(value: Any) -> Any:
    if isinstance(value, dict):
        return redact_payload(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    return value


def redact_payload(payload: dict[str, Any]) -> dict[str, Any]:
    redacted: dict[str, Any] = {}
    for key, value in payload.items():
        if is_sensitive_key(key):
            redacted[key] = "[REDACTED]"
        elif isinstance(value, dict):
            redacted[key] = redact_payload(value)
        elif isinstance(value, list):
            redacted[key] = [redact_value(item) for item in value]
        else:
            redacted[key] = value
    return redacted
