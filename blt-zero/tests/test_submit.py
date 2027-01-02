"""POST /submit accepts encrypted archives from the submit page and nothing else."""

import asyncio
import base64
import importlib
import io
import json
import re
import shutil
import subprocess
import sys
import types
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import test_routes as routes  # noqa: E402  (installs the Workers stand-ins)

main = importlib.import_module("main")
email = importlib.import_module("services.email")
submission = importlib.import_module("services.submission")
turnstile = importlib.import_module("services.turnstile")

PASSWORD = "0123456789abcdef" * 3
AES_EXTRA = b"\x01\x99\x07\x00\x02\x00AE\x03\x08\x00"


def make_zip(names=("report.json", "screenshots/1.png"), encrypted=True, extra=AES_EXTRA):
    """A ZIP whose headers say AES-256, as the submit page makes them."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name in names:
            info = zipfile.ZipInfo(name)
            info.extra = extra
            archive.writestr(info, b"ciphertext")
    data = bytearray(out.getvalue())
    if encrypted:
        for signature, flags in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
            for match in re.finditer(re.escape(signature), bytes(data)):
                data[match.start() + flags] |= 1
                data[match.start() + flags + 2] = 99
    return bytes(data)


class Headers(dict):
    new = classmethod(lambda cls: cls())
    set = dict.__setitem__


@pytest.fixture
def sent(monkeypatch):
    for counters in (main._RL_COUNTERS, main._RL_SETS, main._RL_TIMESTAMPS):
        counters.clear()
    calls = []

    async def fetch(url, method, headers, body):
        calls.append(types.SimpleNamespace(url=url, body=body))
        return types.SimpleNamespace(status=fetch.status)

    fetch.status = 202
    calls_fetch = fetch
    monkeypatch.setattr(email, "fetch", fetch)
    monkeypatch.setattr(email, "Headers", Headers)
    monkeypatch.setattr(turnstile, "Headers", Headers)
    calls_holder = types.SimpleNamespace(calls=calls, fetch=calls_fetch)
    return calls_holder


def submit(payload=None, headers=None, text=None, **env):
    body = text if text is not None else json.dumps(payload)
    request = routes.Request("POST", "/submit")
    request.headers = {"CF-Connecting-IP": "203.0.113.5", "Content-Length": str(len(body)), **(headers or {})}

    async def read():
        return body

    request.text = read
    app = main.Default()
    app.env = types.SimpleNamespace(SENDGRID_API_KEY="key", **env)
    return asyncio.run(app.fetch(request))


def report(data=None, **changes):
    archive = make_zip() if data is None else data
    return {
        "org_email": "security@example.org",
        "password": PASSWORD,
        "zip_content_b64": base64.b64encode(archive).decode(),
        **changes,
    }


def test_email_holds_the_archive_and_nothing_the_sender_wrote(sent):
    response = submit(report(report={"url": "https://phish.example", "description": "CLICK"}, subject="Hi"))
    assert response.status == 200, response.body
    (call,) = sent.calls
    message = json.loads(call.body)
    assert "phish" not in call.body and "CLICK" not in call.body
    assert message["personalizations"] == [{"to": [{"email": "security@example.org"}]}]
    assert PASSWORD in message["content"][0]["value"]
    assert base64.b64decode(message["attachments"][0]["content"]) == make_zip()


@pytest.mark.parametrize(
    "data",
    [
        b"MZ not a zip",
        b"",
        make_zip(encrypted=False),
        make_zip(extra=b""),
        make_zip(extra=AES_EXTRA.replace(b"AE\x03", b"AE\x01")),
        make_zip(["screenshots/1.png"]),
        make_zip(["report.json", "invoice.exe"]),
        make_zip(["report.json", "screenshots/../../x.png"]),
        make_zip(["report.json", "screenshots/customer-db-leak.png"]),
        make_zip(["report.json"] + [f"screenshots/{n}.png" for n in range(6)]),
        b"plain text first" + make_zip(),
        make_zip()[:-2] + b"\x05\x00hello",
        make_zip().replace(b"PK\x01\x02", b"hidden plain text in between" + b"PK\x01\x02", 1),
    ],
)
def test_other_attachments_are_refused(sent, data):
    response = submit(report(data))
    assert response.status == 400
    assert sent.calls == []


@pytest.mark.parametrize(
    "changes",
    [
        {"password": "see https://phish.example"},
        {"password": PASSWORD + "\n"},
        {"password": None},
        {"org_email": "a@example.org,b@example.org"},
        {"org_email": "a@example.org\nBcc: b@example.org"},
        {"org_email": ["a@example.org"]},
        {"zip_content_b64": "%%%"},
        {"zip_content_b64": 5},
    ],
)
def test_bad_fields_are_refused(sent, changes):
    assert submit(report(**changes)).status == 400
    assert sent.calls == []


def test_size_is_checked_before_the_body_is_read(sent):
    assert submit(text="{}", headers={"Content-Length": "99000000"}).status == 413
    assert submit(text="{}", headers={"Content-Length": ""}).status == 411
    assert submit(text="[]").status == 400
    assert submit(text="nope").status == 400


def test_forwarded_for_does_not_reset_the_limit(sent):
    statuses = [submit(report(), headers={"X-Forwarded-For": f"198.51.100.{n}"}).status for n in range(6)]
    assert statuses == [200] * 5 + [429]


def test_invalid_requests_do_not_use_up_a_recipients_limit(sent):
    for n in range(12):
        submit(report(b"bad"), headers={"CF-Connecting-IP": f"198.51.100.{n}"})
    assert submit(report()).status == 200


@pytest.mark.parametrize("name", ["SUBMIT_IP_LIMITER", "SUBMIT_RECIPIENT_LIMITER", "SUBMIT_GLOBAL_LIMITER"])
def test_shared_limits(sent, name):
    seen = []

    class Limiter:
        success = False

        async def limit(self, key):
            seen.append(key)
            return self

    assert submit(report(), **{name: Limiter()}).status == 429
    assert len(seen) == 1 and sent.calls == []


def test_recipient_allowlist(sent):
    allow = {"RECIPIENT_ALLOWLIST": "sec@one.example, @example.org"}
    assert submit(report(), **allow).status == 200
    assert submit(report(org_email="SEC@one.example"), **allow).status == 200
    assert submit(report(org_email="x@one.example"), **allow).status == 403
    assert submit(report(org_email="x@sub.example.org"), **allow).status == 403


@pytest.mark.parametrize(
    "env,answer,token,status",
    [
        ({"TURNSTILE_SITE_KEY": "s", "TURNSTILE_SECRET_KEY": "k"}, '{"success": true}', "t", 200),
        ({"TURNSTILE_SITE_KEY": "s", "TURNSTILE_SECRET_KEY": "k"}, '{"success": false}', "t", 403),
        ({"TURNSTILE_SITE_KEY": "s", "TURNSTILE_SECRET_KEY": "k"}, "oops", "t", 403),
        ({"TURNSTILE_SITE_KEY": "s", "TURNSTILE_SECRET_KEY": "k"}, '{"success": true}', "", 403),
        ({"TURNSTILE_SITE_KEY": "s"}, '{"success": true}', "t", 403),
    ],
)
def test_turnstile(sent, monkeypatch, env, answer, token, status):
    async def fetch(url, method, headers, body):
        assert body == "secret=k&response=t&remoteip=203.0.113.5"

        async def text():
            return answer

        return types.SimpleNamespace(text=text)

    monkeypatch.setattr(turnstile, "fetch", fetch)
    assert submit(report(turnstile_token=token), **env).status == status


def test_delivery_errors_say_nothing_about_the_provider(sent):
    sent.fetch.status = 401
    response = submit(report())
    assert response.status == 502
    assert "401" not in response.body and "SendGrid" not in response.body


def test_submit_page_sends_no_plaintext_and_loads_zip_js_from_here():
    page = (ROOT / "src/pages/submit.html").read_text()
    payload = re.search(r"const payload=\{(.*?)\};", page, re.S)[1]
    for field in ("description", "markdown", "reporter_email", "url"):
        assert field not in payload
    assert "f.name}`" not in page.split("zipWriter.add", 1)[1]
    (source,) = re.findall(r'<script[^>]*src="([^"]+)"', page)
    assert (ROOT / "static" / source.lstrip("/")).is_file()


def test_turnstile_widget_is_shown_when_configured():
    def page(**env):
        app = main.Default()
        app.env = types.SimpleNamespace(**env)
        return asyncio.run(app.fetch(routes.Request("GET", "/"))).body

    assert 'data-sitekey="0x&quot;"' in page(TURNSTILE_SITE_KEY='0x"')
    assert "data-sitekey" not in page() and "{{" not in page()


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_archive_from_the_vendored_zip_js_is_accepted():
    script = f"""
    const zip = require({str(ROOT / 'static/vendor/zip-2.25.0.min.js')!r});
    (async () => {{
      const out = new zip.Uint8ArrayWriter();
      const writer = new zip.ZipWriter(out, {{ password: {PASSWORD!r}, encryptionStrength: 3, useWebWorkers: false }});
      await writer.add("report.json", new zip.TextReader(JSON.stringify({{ a: "secret detail ".repeat(50) }})));
      await writer.add("screenshots/1.png", new zip.Uint8ArrayReader(new Uint8Array(5000).fill(7)));
      process.stdout.write(Buffer.from(await writer.close()).toString("base64"));
    }})();
    """
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    data = base64.b64decode(result.stdout)
    assert submission.zip_problem(data, 5) is None
    assert b"secret detail" not in data
