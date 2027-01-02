"""Season standings (the BLT Top 50) from the synced git.owaspblt.org cache.

A hackathon with a ``season`` block is ranked by points instead of merged pull requests. The points
are the forge's own Activity weights (read from its ``pulse`` API, so the two agree when they
change), with caps on top. ``docs/top-50-plan.md`` has the rules in prose.

- merged pull request: full points, or ``smallPullPoints`` when it changes fewer than
  ``smallPullLines`` lines outside docs and lockfiles. At most ``mergedPerDay`` and
  ``mergedPerMonth`` count per person, earliest first. It is pending until it has been merged for
  ``stayMergedDays``, and earns nothing if a merged "Revert ..." pull undoes it in that time.
- review: needs a written body or a line comment. One per reviewer and pull, the first
  ``reviewsPerPull`` contributors on a pull, and one per reviewer and author each week.
- issue: accepted by ForkBot's triage (at most ``acceptedPerDay``), and closing an accepted issue.

Opening pulls or issues, commits and comments earn nothing here. The forge gives a point per commit,
but commits carry git names rather than accounts, and a merged pull already pays for them.
"""

import re
from collections import Counter
from datetime import datetime, timedelta

DEFAULT_WEIGHTS = {"merged": 10, "reviews": 4, "issuesClosed": 3, "issuesAccepted": 2}
DEFAULTS = {
    "size": 50, "mergedPerDay": 3, "mergedPerMonth": 20, "smallPullLines": 10, "smallPullPoints": 1,
    "stayMergedDays": 14, "reviewsPerPull": 2, "acceptedPerDay": 3,
}
AUTOMATED = re.compile(r"(\[bot\]|(^|[\s_-])bot|-actions?|renovate)$|^(forkbot|dependabot|claude|codex|copilot.*)$",
                       re.IGNORECASE)
REVERT = re.compile(r"^\s*(?:[\w.()-]+:\s*)?revert\b", re.IGNORECASE)
REVERTED_NUMBER = re.compile(r"(?:#|/pulls?/)(\d+)\b")
REVERTED_TITLE = re.compile(r"[\"“](.+)[\"”]")


def parse_time(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else None


def reverted_pulls(pulls):
    """{number: when it was reverted}, from merged pulls titled ``Revert ...``."""
    found = {}
    for revert in pulls:
        if not revert.get("merged_at") or not REVERT.match(revert.get("title") or ""):
            continue
        when = parse_time(revert["merged_at"])
        numbers = {int(n) for n in REVERTED_NUMBER.findall(revert["title"])}
        quoted = REVERTED_TITLE.search(revert["title"])
        for pull in pulls:
            if pull is revert or not pull.get("merged_at") or parse_time(pull["merged_at"]) > when:
                continue
            if pull["number"] in numbers or (quoted and pull.get("title") == quoted.group(1)):
                found[pull["number"]] = min(when, found.get(pull["number"], when))
    return found


class Standings:
    """Collects credits per person; names compare without case, and aliases join accounts."""

    def __init__(self, config):
        self.aliases = {k.lower(): v.lower() for k, v in (config.get("aliases") or {}).items()}
        self.people = {}

    def key(self, login):
        login = str(login or "").lower()
        return self.aliases.get(login, login)

    def add(self, user, kind, points, when, pending=False):
        key = self.key(user["login"])
        row = self.people.setdefault(key, {
            "username": user["login"], "url": user.get("html_url", ""), "avatar": user.get("avatar_url", ""),
            "points": 0, "pendingPoints": 0, "merged": 0, "smallMerged": 0, "pendingMerged": 0,
            "reviews": 0, "issuesAccepted": 0, "issuesClosed": 0, "last": ""})
        if user["login"].lower() == key:  # show the main account, not an alias
            row.update(username=user["login"], url=user.get("html_url", ""))
        row["pendingMerged" if pending else kind] += 1
        row["pendingPoints" if pending else "points"] += points
        if points and not pending:
            row["last"] = max(row["last"], when.isoformat())


def compute(cache, config, start_dt, end_dt, now):
    """The ``season`` block of a hackathon's stats."""
    rules = {**DEFAULTS, **{k: v for k, v in config.items() if k in DEFAULTS}}
    weights = {k: int((cache.get("weights") or {}).get(k, v)) for k, v in DEFAULT_WEIGHTS.items()}
    board = Standings(config)
    skip_pulls = {int(n) for n in config.get("excludePulls") or {}}
    full_pulls = {int(n) for n in config.get("fullPointPulls") or []}
    stay = timedelta(days=rules["stayMergedDays"])

    def records(kind):
        return [e["record"] for e in (cache.get(kind) or {}).values() if e.get("record")]

    def counts(user):
        return bool(user and user.get("login")) and not AUTOMATED.search(user["login"])

    def inside(when):
        return when is not None and start_dt <= when <= end_dt

    pulls = [p for p in records("pulls") if not p.get("deleted") and not p.get("automated")]
    reverted = reverted_pulls(pulls)

    per_day, per_month = Counter(), Counter()
    merged = [p for p in pulls if inside(parse_time(p.get("merged_at"))) and counts(p["user"])]
    for pull in sorted(merged, key=lambda p: (p["merged_at"], p["number"])):
        when = parse_time(pull["merged_at"])
        number = pull["number"]
        undone = reverted.get(number)
        if (number in skip_pulls or not pull.get("aiModel") or REVERT.match(pull.get("title") or "")
                or (undone and undone - when <= stay)):
            continue
        person = board.key(pull["user"]["login"])
        day, month = (person, when.date()), (person, when.year, when.month)
        if per_day[day] >= rules["mergedPerDay"] or per_month[month] >= rules["mergedPerMonth"]:
            continue
        per_day[day] += 1
        per_month[month] += 1
        lines = pull.get("codeLines")  # None: the diff could not be read, so give full points
        small = lines is not None and lines < rules["smallPullLines"] and number not in full_pulls
        board.add(pull["user"], "smallMerged" if small else "merged",
                  min(rules["smallPullPoints"], weights["merged"]) if small else weights["merged"],
                  when, pending=now - when < stay)

    maintainers = {board.key(name) for name in config.get("maintainers") or []}
    reviews = sorted(((r, p) for p in pulls if p["number"] not in skip_pulls
                      for r in p.get("reviews") or [] if r.get("kind") == "review" and r.get("substantive")
                      and counts(r["user"]) and inside(parse_time(r.get("submitted_at")))),
                     key=lambda item: (item[0]["submitted_at"], item[0]["id"]))
    reviewed, slots, weekly = set(), Counter(), set()
    for review, pull in reviews:
        when = parse_time(review["submitted_at"])
        who, author = board.key(review["user"]["login"]), board.key(pull["user"]["login"])
        week = (who, author, when.isocalendar()[:2])
        if who == author or who in {board.key(c) for c in pull.get("coAuthors") or []}:
            continue
        if (who, pull["number"]) in reviewed or week in weekly:
            continue
        if who not in maintainers:  # maintainers' reviews don't use up contributors' places
            if slots[pull["number"]] >= rules["reviewsPerPull"]:
                continue
            slots[pull["number"]] += 1
        reviewed.add((who, pull["number"]))
        weekly.add(week)
        board.add(review["user"], "reviews", weights["reviews"], when)

    accepted_days = Counter()
    for issue in sorted(records("issues"), key=lambda i: (i.get("accepted_at") or "", i["number"])):
        accepted = parse_time(issue.get("accepted_at"))
        if accepted is None:
            continue
        if inside(accepted) and counts(issue["user"]):
            day = (board.key(issue["user"]["login"]), accepted.date())
            accepted_days[day] += 1
            if accepted_days[day] <= rules["acceptedPerDay"]:
                board.add(issue["user"], "issuesAccepted", weights["issuesAccepted"], accepted)
        closed = parse_time(issue.get("closed_at"))
        if inside(closed) and counts(issue.get("closed_by")):
            board.add(issue["closed_by"], "issuesClosed", weights["issuesClosed"], closed)

    removed = {board.key(name): reason for name, reason in (config.get("excludePeople") or {}).items()}
    ranked = sorted((row for row in board.people.values() if row["points"] or row["pendingPoints"]),
                    key=lambda r: (-r["points"], -r["merged"] - r["smallMerged"], -r["pendingPoints"],
                                   r["last"], r["username"].lower()))
    standings, apart = [], []
    for row in ranked:
        key = board.key(row["username"])
        if key in removed:
            continue
        (apart if key in maintainers else standings).append(row)
    for index, row in enumerate(standings, 1):
        row["rank"] = index
    return {
        "size": rules["size"], "weights": weights, "rules": rules, "finalAt": config.get("finalAt"),
        "standings": standings, "maintainers": apart,
        "removed": [{"username": name, "reason": reason}
                    for name, reason in (config.get("excludePeople") or {}).items()],
    }
