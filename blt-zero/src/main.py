import base64
import binascii
import json
from datetime import datetime, timezone
from workers import WorkerEntrypoint, Response
from js import URL

from services.templates import (
    admin_onboard_page,
    docs_decrypt,
    docs_org_onboarding,
    docs_security,
    submit_page,
)
from services.email import send_email
from services.submission import recipient_allowed, valid_email, valid_password, zip_problem
from services.turnstile import turnstile_configured, turnstile_passed


# ----------------------------
# Utilities (self-contained)
# ----------------------------
def html_response(body: str, status: int = 200):
    return Response(
        body, status=status, headers={"content-type": "text/html; charset=utf-8"}
    )


def sha256_hex(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def get_client_ip(request):
    """The address Cloudflare saw. Other headers, such as X-Forwarded-For, are the sender's to choose."""
    return request.headers.get("CF-Connecting-IP") or "0.0.0.0"


def page_error(error):
    print(f"page failed to render: {type(error).__name__}: {error}")
    return Response.json({"error": "the page could not be loaded"}, status=500)


def minute_bucket_iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M")


def hour_bucket_iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H")


def day_bucket_iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d")


# ----------------------------
# SendGrid Status Helper
# ----------------------------
def _sendgrid_status(env):
    return "OK" if getattr(env, "SENDGRID_API_KEY", None) else "not configured"


def _app_origin(env, url):
    origin = getattr(env, "APP_ORIGIN", None) or getattr(url, "origin", "")
    return str(origin).rstrip("/")


# ----------------------------
# In-memory rate limiting
# ----------------------------
_RL_COUNTERS = {}
_RL_SETS = {}
_RL_TIMESTAMPS = {}
_RL_LAST_CLEANUP_TS = 0.0

def _cleanup_old_buckets(ttl_seconds: int = 86400):
    """
    Remove old rate-limit keys to prevent memory leaks.
    Default TTL = 1 day.
    """
    now = datetime.now(timezone.utc).timestamp()
    to_delete = []

    for key, ts in _RL_TIMESTAMPS.items():
        if now - ts > ttl_seconds:
            to_delete.append(key)

    for key in to_delete:
        _RL_TIMESTAMPS.pop(key, None)
        _RL_COUNTERS.pop(key, None)
        _RL_SETS.pop(key, None)

def _incr_counter(key: str) -> int:
    now = datetime.now(timezone.utc).timestamp()
    _RL_TIMESTAMPS[key] = now
    _RL_COUNTERS[key] = _RL_COUNTERS.get(key, 0) + 1
    return _RL_COUNTERS[key]


def _get_set(key: str):
    now = datetime.now(timezone.utc).timestamp()
    s = _RL_SETS.get(key)
    if s is None:
        s = set()
        _RL_SETS[key] = s
    _RL_TIMESTAMPS[key] = now
    return s


def _limit_exceeded(current: int, limit: int) -> bool:
    return current > limit


async def _over_shared_limit(env, binding: str, key: str) -> bool:
    """Checks a Workers rate limiting binding, which all isolates in a location share."""
    limiter = getattr(env, binding, None)
    if limiter is None:
        return False
    return not (await limiter.limit(key=key)).success


def _check_rate_limits(env, ip: str, org_email: str):
    now = datetime.now(timezone.utc)
    now_ts = now.timestamp()
    global _RL_LAST_CLEANUP_TS
    b_min, b_hr, b_day = (
        minute_bucket_iso(now),
        hour_bucket_iso(now),
        day_bucket_iso(now),
    )

    ttl = int(getattr(env, "RL_TTL_SECONDS", "86400"))
    if now_ts - _RL_LAST_CLEANUP_TS >= 60:
        _cleanup_old_buckets(ttl)
        _RL_LAST_CLEANUP_TS = now_ts

    ip_min = int(getattr(env, "RL_IP_PER_MINUTE", "5"))
    ip_hr = int(getattr(env, "RL_IP_PER_HOUR", "50"))
    ip_day = int(getattr(env, "RL_IP_PER_DAY", "200"))
    em_hr = int(getattr(env, "RL_EMAIL_PER_HOUR", "10"))
    emd_hr = int(getattr(env, "RL_EMAIL_DOMAIN_PER_HOUR", "20"))
    de_iphr = int(getattr(env, "RL_DISTINCT_EMAILS_PER_IP_PER_HOUR", "10"))
    glob_min = int(getattr(env, "RL_GLOBAL_PER_MINUTE", "30"))

    org_email_lc = org_email.lower()
    email_domain = org_email_lc.split("@")[-1] if "@" in org_email_lc else "invalid"

    if _limit_exceeded(_incr_counter(f"g:m:{b_min}"), glob_min):
        return "global rate limit exceeded (per minute)"
    if _limit_exceeded(_incr_counter(f"ip:{ip}:m:{b_min}"), ip_min):
        return "ip rate limit exceeded (per minute)"
    if _limit_exceeded(_incr_counter(f"ip:{ip}:h:{b_hr}"), ip_hr):
        return "ip rate limit exceeded (per hour)"
    if _limit_exceeded(_incr_counter(f"ip:{ip}:d:{b_day}"), ip_day):
        return "ip rate limit exceeded (per day)"
    if _limit_exceeded(_incr_counter(f"email:{org_email_lc}:h:{b_hr}"), em_hr):
        return "recipient email rate limit exceeded (per hour)"
    if _limit_exceeded(_incr_counter(f"edomain:{email_domain}:h:{b_hr}"), emd_hr):
        return "recipient email domain rate limit exceeded (per hour)"

    s = _get_set(f"ip:{ip}:distinct_emails:h:{b_hr}")
    s.add(org_email_lc)
    if len(s) > de_iphr:
        return "too many different recipient emails from this IP (per hour)"

    return None


# ----------------------------
# Worker Entrypoint
# ----------------------------
class Default(WorkerEntrypoint):
    async def fetch(self, request):
        env = self.env
        url = URL.new(request.url)

        # Home page
        if request.method == "GET" and url.pathname == "/":
            try:
                html = submit_page(
                    {
                        "maxFiles": int(getattr(env, "ZIP_MAX_FILES", "5")),
                        "maxTotalBytes": int(
                            getattr(env, "ZIP_MAX_TOTAL_BYTES", "5242880")
                        ),
                        "turnstileSiteKey": getattr(env, "TURNSTILE_SITE_KEY", None) or "",
                    }
                )
                status = _sendgrid_status(env)
                html = html.replace("{{SENDGRID_STATUS}}", status)
                return html_response(html)
            except Exception as e:
                return page_error(e)

        if request.method == "GET" and url.pathname == "/docs/security":
            try:
                return html_response(docs_security())
            except Exception as e:
                return page_error(e)

        if request.method == "GET" and url.pathname == "/docs/org-onboarding":
            try:
                return html_response(docs_org_onboarding(_app_origin(env, url)))
            except Exception as e:
                return page_error(e)

        if request.method == "GET" and url.pathname == "/docs/decrypt":
            try:
                return html_response(docs_decrypt())
            except Exception as e:
                return page_error(e)

        if request.method == "GET" and url.pathname == "/admin/onboard":
            try:
                turnstile_site_key = getattr(env, "TURNSTILE_SITE_KEY", "")
                return html_response(
                    admin_onboard_page(turnstile_site_key=turnstile_site_key)
                )
            except Exception as e:
                return page_error(e)

        # ZIP-only submission
        if request.method == "POST" and url.pathname == "/submit":
            return await self.submit(request)

        return Response("Not found", status=404)

    async def submit(self, request):
        """Emails an encrypted report. The body holds the recipient, the archive and its password only."""
        env = self.env
        ip = get_client_ip(request)

        def refuse(message, status=400):
            return Response.json({"error": message}, status=status)

        max_b64_size = int(getattr(env, "ZIP_MAX_B64_SIZE", "7000000"))
        try:
            length = int(request.headers.get("Content-Length") or "")
        except ValueError:
            return refuse("content-length required", 411)
        if length > max_b64_size + 10_000:
            return refuse("request too large", 413)
        if await _over_shared_limit(env, "SUBMIT_IP_LIMITER", ip):
            return refuse("ip rate limit exceeded (per minute)", 429)

        try:
            # Parsed here because request.json() can hand back a JavaScript object.
            payload = json.loads(await request.text())
        except Exception:
            return refuse("invalid json")
        if not isinstance(payload, dict):
            return refuse("json object required")

        org_email = payload.get("org_email")
        password = payload.get("password")
        zip_b64 = payload.get("zip_content_b64")
        if not valid_email(org_email):
            return refuse("valid org_email required")
        if not recipient_allowed(org_email, getattr(env, "RECIPIENT_ALLOWLIST", None) or ""):
            return refuse("this organization does not receive reports through BLT-Zero", 403)
        if not valid_password(password):
            return refuse("the password must be the one generated by the submit page")
        if not isinstance(zip_b64, str) or not zip_b64:
            return refuse("zip_content_b64 must be a base64 string")
        if len(zip_b64) > max_b64_size:
            return refuse("base64 payload too large")
        try:
            zip_bytes = base64.b64decode(zip_b64, validate=True)
        except (binascii.Error, ValueError):
            return refuse("invalid base64 encoding for zip")
        max_total_bytes = int(getattr(env, "ZIP_MAX_TOTAL_BYTES", "5242880"))
        if len(zip_bytes) > max_total_bytes:
            return refuse(f"total size exceeds {max_total_bytes} bytes")
        problem = zip_problem(zip_bytes, int(getattr(env, "ZIP_MAX_FILES", "5")))
        if problem:
            return refuse(problem)

        if turnstile_configured(env) and not await turnstile_passed(
            env, payload.get("turnstile_token"), ip
        ):
            return refuse("please complete the verification challenge and try again", 403)

        if await _over_shared_limit(env, "SUBMIT_RECIPIENT_LIMITER", org_email.lower()):
            return refuse("recipient email rate limit exceeded (per minute)", 429)
        if await _over_shared_limit(env, "SUBMIT_GLOBAL_LIMITER", "all"):
            return refuse("global rate limit exceeded (per minute)", 429)
        err = _check_rate_limits(env, ip, org_email)
        if err:
            return refuse(err, 429)

        artifact_hash = sha256_hex(zip_bytes)
        body = "\n".join(
            [
                f"Recipient: {org_email}",
                "",
                "Someone used BLT-Zero to send you a vulnerability report. BLT has not reviewed it.",
                "It is attached as an AES-256 encrypted ZIP archive; the details are inside.",
                f"Password (store safely): {password}",
                "",
                f"Artifact SHA-256: {artifact_hash}",
            ]
        )
        try:
            await send_email(
                env,
                org_email,
                f"BLT-Zero ZIP Report — {artifact_hash[:12]}",
                body,
                attachment_name=f"blt-zero-report-{artifact_hash[:12]}.zip",
                attachment_data=zip_bytes,
                attachment_content_type="application/zip",
            )
        except Exception as error:
            print(f"email delivery failed: {error}")
            return refuse("the report could not be delivered; please try again later", 502)

        return Response.json(
            {"ok": True, "artifact_hash": artifact_hash, "encryption_used": "aes256"}
        )
