"""Slack message counts from channel history, with a bot token (used by slack_activity.py).

A workspace whose secret is a bot token (``SLACK_BOT_TOKEN_OWASP`` / ``SLACK_BOT_TOKEN_BLT``) is
counted from the public channels the bot has joined, instead of with ``search.messages`` (which
needs a user token with ``search:read``, and so a reinstall the workspace admins must approve).
Bot scopes used: ``users:read`` (the member directory), ``channels:read`` and ``channels:history``.

Participants are matched to Slack members automatically: a git.owaspblt.org username matches the
one member whose Slack username or display name is the same once lowercased and stripped of
punctuation (real names are not used: a first name would too often be someone else) (``hrinkar01`` = ``Hrinkar01`` = ``hrinkar-01``). No match, or more than one, means
no Slack count. The hackathon's ``slackUsersFile`` still overrides a match (a handle or member id),
and ``-`` leaves a person out.

Incremental and resumable, like the forge sync:
- the directory (``users.list``) is read page by page, only while someone is unmatched, and a
  person with no match is looked up again after a week;
- the bot's channels (``users.conversations``) are listed once a day;
- each channel is read from where it stopped, in steps of at most ``CHUNK_DAYS``, and the last
  ``RESCAN_DAYS`` (at most half a step) are read again each time so late thread replies count. A
  step counts top-level messages and the thread replies that fall inside it, per member and day, and
  replaces those days. A step the run cannot finish is dropped, and that channel's next step is half
  as long (down to a day), so a busy channel still moves forward; finished steps grow back.

What counts: messages people post (plain, file shares, /me, replies also sent to the channel);
joins, leaves, bot posts and other system messages do not.
"""

import json
import logging
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

API = "https://slack.com/api"
PAGE = 200
CHUNK_DAYS = 31
RESCAN_DAYS = 14
CHANNELS_EVERY = timedelta(hours=24)
UNMATCHED_RETRY = timedelta(days=7)
COUNTED_SUBTYPES = {"", "thread_broadcast", "file_share", "me_message"}
MEMBER_ID = re.compile(r"^[UW][A-Z0-9]{6,}$")
# Slack's per-method tiers: users.list is Tier 2 (about 20 a minute); the rest are Tier 3 (50).
METHOD_INTERVAL = {"users.list": 3.2}


class SlackRateLimited(Exception):
    def __init__(self, retry_after):
        super().__init__(retry_after)
        self.retry_after = retry_after


class OutOfBudget(Exception):
    """This run has made its allowed number of Slack calls."""


class SlackError(Exception):
    """Slack answered ok: false (or not at all); the message is Slack's error code."""


def norm(text):
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")) if text else None


def day_of(ts):
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).date().isoformat()


class Calls:
    """Spaces and caps the Slack calls of one run."""

    def __init__(self, token, max_calls, interval, deadline=None, opener=urlopen, sleep=time.sleep):
        self.token = token
        self.max_calls = max_calls
        self.interval = interval
        self.deadline = deadline
        self.opener = opener
        self.sleep = sleep
        self.made = 0

    def get(self, method, params):
        interval = max(self.interval, METHOD_INTERVAL.get(method, 0))
        if self.made >= self.max_calls or (self.deadline and self.deadline.remaining() < interval + 5):
            raise OutOfBudget()
        if self.made:
            self.sleep(interval)
        self.made += 1
        request = Request(f"{API}/{method}?{urlencode(params)}", headers={
            "Authorization": f"Bearer {self.token}",
            "User-Agent": "BLT-Hackathons-Stats-Fetcher/2.0",
        })
        try:
            with self.opener(request, timeout=20) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code == 429:
                raise SlackRateLimited(int((exc.headers or {}).get("Retry-After", "60") or 60))
            raise SlackError(f"http_{exc.code}")
        except (URLError, ValueError, OSError) as exc:
            raise SlackError(type(exc).__name__)
        if not data.get("ok"):
            if data.get("error") == "ratelimited":
                raise SlackRateLimited(60)
            raise SlackError(str(data.get("error") or "unknown"))
        return data


def member_keys(member):
    profile = member.get("profile") or {}
    keys = {norm(member.get("name")), norm(profile.get("display_name")),
            norm(profile.get("display_name_normalized"))}
    return {k for k in keys if len(k) >= 3}


def wanted_keys(people):
    """{username: set of normalized names} for the people a directory pass looks for."""
    found = {}
    for username, handle in people.items():
        key = norm(handle if handle else username)
        if len(key) >= 3:
            found[username] = {key}
    return found


def match_members(calls, state, people, now):
    """Fill ``state["ids"]`` ({username: member id, or "" for no unique match}).

    ``people`` is {username: explicit handle or None}; member ids in it are used as they are.
    """
    ids = state.setdefault("ids", {})
    for username, handle in people.items():
        if handle and MEMBER_ID.match(handle):
            ids[username] = handle
    for username in list(ids):
        if username not in people:
            del ids[username]
    directory = state.setdefault("directory", {})
    if directory.get("cursor"):  # a pass that an earlier run did not finish
        todo = {u: people[u] for u in directory.get("people") or [] if u in people}
    else:
        done = parse_iso(directory.get("doneAt"))
        retry = done is None or now - done >= UNMATCHED_RETRY
        todo = {u: h for u, h in people.items() if u not in ids or (ids[u] == "" and retry)}
        if not todo:
            return
        directory.update(people=sorted(todo), hits={})
    looking = wanted_keys(todo)
    hits = directory.setdefault("hits", {})
    while True:
        params = {"limit": PAGE}
        if directory.get("cursor"):
            params["cursor"] = directory["cursor"]
        data = calls.get("users.list", params)
        for member in data.get("members") or []:
            if member.get("deleted") or member.get("is_bot") or member.get("id") == "USLACKBOT":
                continue
            keys = member_keys(member)
            for username, names in looking.items():
                if names & keys and member["id"] not in hits.setdefault(username, []):
                    hits[username].append(member["id"])
        directory["cursor"] = ((data.get("response_metadata") or {}).get("next_cursor")) or ""
        if not directory["cursor"]:
            break
    for username in todo:
        found = hits.get(username) or []
        ids[username] = found[0] if len(found) == 1 else ""
    directory.update(hits={}, people=[], doneAt=iso(now))


def bot_channels(calls, state, now):
    """Ids of the public channels the bot is in, listed at most once a day."""
    listed = state.setdefault("channelList", {})
    when = parse_iso(listed.get("at"))
    if when and now - when < CHANNELS_EVERY:
        return listed.get("ids") or []
    found, cursor = [], ""
    while True:
        params = {"types": "public_channel", "exclude_archived": "true", "limit": PAGE}
        if cursor:
            params["cursor"] = cursor
        data = calls.get("users.conversations", params)
        found += [c["id"] for c in data.get("channels") or [] if c.get("id")]
        cursor = ((data.get("response_metadata") or {}).get("next_cursor")) or ""
        if not cursor:
            break
    listed.update(ids=sorted(set(found)), at=iso(now))
    return listed["ids"]


def counted(message):
    return bool(message.get("user")) and not message.get("bot_id") and message.get("subtype", "") in COUNTED_SUBTYPES


def scan_step(calls, channel, start_dt, window_end, through, chunk_days=CHUNK_DAYS):
    """(first day, last moment, {day: {member: n}}) for the next step of one channel."""
    rescan = min(RESCAN_DAYS, chunk_days // 2)
    begin = start_dt if not through else max(start_dt, through - timedelta(days=rescan))
    begin = max(start_dt, begin.replace(hour=0, minute=0, second=0, microsecond=0))
    end = min(window_end, begin + timedelta(days=chunk_days))
    low, high = begin.timestamp(), end.timestamp()
    days = {}

    def add(message):
        if counted(message) and low <= float(message["ts"]) <= high:
            per_day = days.setdefault(day_of(message["ts"]), {})
            per_day[message["user"]] = per_day.get(message["user"], 0) + 1

    cursor = ""
    while True:
        params = {"channel": channel, "oldest": f"{low:.6f}", "latest": f"{high:.6f}", "inclusive": "true",
                  "limit": PAGE}
        if cursor:
            params["cursor"] = cursor
        data = calls.get("conversations.history", params)
        for message in data.get("messages") or []:
            add(message)
            if message.get("reply_count") and float(message.get("latest_reply") or 0) >= low:
                replies_cursor = ""
                while True:
                    reply_params = {"channel": channel, "ts": message["ts"], "oldest": f"{low:.6f}",
                                    "latest": f"{high:.6f}", "inclusive": "true", "limit": PAGE}
                    if replies_cursor:
                        reply_params["cursor"] = replies_cursor
                    replies = calls.get("conversations.replies", reply_params)
                    for reply in replies.get("messages") or []:
                        if reply.get("ts") != message["ts"] and reply.get("subtype") != "thread_broadcast":
                            add(reply)  # a broadcast reply is also in the channel history
                    replies_cursor = ((replies.get("response_metadata") or {}).get("next_cursor")) or ""
                    if not replies_cursor:
                        break
        cursor = ((data.get("response_metadata") or {}).get("next_cursor")) or ""
        if not cursor:
            break
    return begin.date().isoformat(), end, days


def refresh_channels(calls, state, start_dt, window_end, now):
    """Read the next steps of the bot's channels until the run's calls run out."""
    channels = state.setdefault("channels", {})
    member_of = bot_channels(calls, state, now)
    for channel in list(channels):
        if channel not in member_of:
            del channels[channel]
    order = sorted(member_of, key=lambda c: (channels.get(c) or {}).get("through") or "")
    for channel in order:
        entry = channels.setdefault(channel, {"through": "", "days": {}})
        through = parse_iso(entry.get("through"))
        while not through or through < window_end:
            chunk = int(entry.get("chunk") or CHUNK_DAYS)
            made = calls.made
            try:
                first_day, end, days = scan_step(calls, channel, start_dt, window_end, through, chunk)
            except OutOfBudget:
                if calls.made > made:  # the step itself was too big, not just the run's last one
                    entry["chunk"] = max(1, chunk // 2)
                raise
            entry["chunk"] = min(CHUNK_DAYS, chunk * 2)
            last_day = end.date().isoformat()
            kept = {d: v for d, v in entry["days"].items() if not (first_day <= d <= last_day)}
            kept.update(days)
            entry["days"] = kept
            entry["through"] = iso(end)
            through = end
    return len(member_of)


def totals(state, start_dt, end_dt):
    """{member id: messages} inside the event, over every channel."""
    first, last = start_dt.date().isoformat(), end_dt.date().isoformat()
    found = {}
    for entry in (state.get("channels") or {}).values():
        for day, per_member in (entry.get("days") or {}).items():
            if first <= day <= last:
                for member, n in per_member.items():
                    found[member] = found.get(member, 0) + n
    return found


def refresh(token, state, people, start_dt, end_dt, now, max_calls, interval, deadline=None,
            opener=urlopen, sleep=time.sleep):
    """Update one workspace's ``state``; return ({username: count or None}, calls made, error)."""
    calls = Calls(token, max_calls, interval, deadline, opener, sleep)
    error = ""
    try:
        match_members(calls, state, people, now)
        if now >= start_dt:
            refresh_channels(calls, state, start_dt, min(now, end_dt), now)
    except OutOfBudget:
        pass
    except SlackRateLimited as limited:
        error = "ratelimited"
        logger.warning("Slack rate limit reached (retry after %ss); continuing next run", limited.retry_after)
    except SlackError as exc:
        error = str(exc)
        logger.warning("Slack error: %s", exc)
    state["lastRun"] = {"at": iso(now), "calls": calls.made, "error": error,
                        "channels": len((state.get("channelList") or {}).get("ids") or [])}
    counts = totals(state, start_dt, end_dt)
    ids = state.get("ids") or {}
    found = {u: (counts.get(ids[u], 0) if ids.get(u) else None) for u in people}
    return found, calls.made, error
