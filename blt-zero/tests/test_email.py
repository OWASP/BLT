import asyncio
import json

from src.services import email


class Env:
    SENDGRID_API_KEY = "key"
    SENDGRID_FROM_EMAIL = "zero@example.org"
    SENDGRID_FROM_NAME = "BLT-Zero"


def test_send_email_turns_off_sendgrid_tracking(monkeypatch):
    sent = {}

    class Accepted:
        status = 202

    async def fake_fetch(url, method, headers, body):
        sent["payload"] = json.loads(body)
        return Accepted()

    monkeypatch.setattr(email, "fetch", fake_fetch)
    asyncio.run(email.send_email(Env(), "org@example.org", "Report", "See https://example.org/r"))

    assert sent["payload"]["tracking_settings"] == {
        "click_tracking": {"enable": False, "enable_text": False},
        "open_tracking": {"enable": False},
    }
