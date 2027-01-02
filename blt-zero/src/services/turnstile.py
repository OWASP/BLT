"""Cloudflare Turnstile check for the submit form."""

import json
from urllib.parse import urlencode

from js import Headers, fetch

VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


def turnstile_configured(env) -> bool:
    return bool(getattr(env, "TURNSTILE_SITE_KEY", None) or getattr(env, "TURNSTILE_SECRET_KEY", None))


async def turnstile_passed(env, token, ip: str) -> bool:
    """True when Cloudflare confirms ``token``. Any error, or a missing secret, counts as a no."""
    secret = getattr(env, "TURNSTILE_SECRET_KEY", None)
    if not secret or not isinstance(token, str) or not 0 < len(token) <= 2048:
        return False
    headers = Headers.new()
    headers.set("content-type", "application/x-www-form-urlencoded")
    try:
        response = await fetch(
            VERIFY_URL,
            method="POST",
            headers=headers,
            body=urlencode({"secret": secret, "response": token, "remoteip": ip}),
        )
        return json.loads(await response.text()).get("success") is True
    except Exception as error:
        print(f"turnstile check failed: {type(error).__name__}")
        return False
