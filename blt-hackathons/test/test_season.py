"""Tests for season standings (season_score.py). Run from blt-hackathons/, no network."""

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fetch_stats  # noqa: E402
import forkmesh_source as fm  # noqa: E402
import season_score  # noqa: E402

START = datetime(2027, 1, 1, tzinfo=timezone.utc)
END = datetime(2027, 3, 31, 23, 59, 59, tzinfo=timezone.utc)
LATER = datetime(2027, 4, 15, tzinfo=timezone.utc)


def user(name):
    return {"login": name, "html_url": f"https://git.example/@{name}", "avatar_url": ""}


def pull(number, author="alice", merged="2027-01-05T10:00:00Z", lines=50, title="blt-x: work", reviews=(), **extra):
    return {"number": number, "title": title, "user": user(author), "merged_at": merged, "codeLines": lines,
            "aiModel": "None", "coAuthors": [], "automated": False, "reviews": [
                {"id": f"{number}:{i}", "kind": kind, "substantive": body, "submitted_at": at, "user": user(who)}
                for i, (who, at, kind, body) in enumerate(reviews)], **extra}


def review(who, at="2027-01-04T10:00:00Z", kind="review", body=True):
    return (who, at, kind, body)


def season(pulls=(), issues=(), now=LATER, weights=None, **config):
    cache = {"pulls": {str(p["number"]): {"record": p} for p in pulls},
             "issues": {str(i["number"]): {"record": i} for i in issues}}
    if weights:
        cache["weights"] = weights
    return season_score.compute(cache, config, START, END, now)


def points(result):
    return {row["username"]: row["points"] for row in result["standings"]}


class PullTests(unittest.TestCase):
    def test_window_size_floor_and_disclosure(self):
        result = season([
            pull(1), pull(2, lines=9), pull(3, "bob", lines=9), pull(4, "carol", lines=None),
            pull(5, "dave", merged="2026-12-31T23:59:59Z"), pull(6, "erin", aiModel=""),
            pull(7, "frank"), pull(8, "renovate[bot]"), pull(9, "gina", merged=None),
        ], fullPointPulls=[3], excludePulls={7: "spam"})
        self.assertEqual(points(result), {"alice": 11, "bob": 10, "carol": 10})

    def test_day_and_month_caps(self):
        pulls = [pull(n, merged=f"2027-01-{1 + n // 4:02d}T10:00:00Z") for n in range(40)]  # 4 a day
        self.assertEqual(points(season(pulls[:4]))["alice"], 30)
        self.assertEqual(points(season(pulls))["alice"], 200)
        self.assertEqual(points(season(pulls + [pull(99, merged="2027-02-01T10:00:00Z")]))["alice"], 210)

    def test_pending_until_merged_for_14_days(self):
        merged_at = datetime(2027, 1, 5, 10, tzinfo=timezone.utc)
        row = season([pull(1)], now=merged_at + timedelta(days=13))["standings"][0]
        self.assertEqual((row["points"], row["pendingPoints"], row["merged"], row["pendingMerged"]), (0, 10, 0, 1))
        row = season([pull(1)], now=merged_at + timedelta(days=14))["standings"][0]
        self.assertEqual((row["points"], row["pendingPoints"]), (10, 0))

    def test_reverts(self):
        undone = pull(1, title="blt-x: add a thing")
        quick = pull(2, "bob", merged="2027-01-10T10:00:00Z", title='Revert "blt-x: add a thing"')
        late = pull(3, "bob", merged="2027-02-10T10:00:00Z", title="blt-x: revert #1")
        self.assertEqual(points(season([undone, quick])), {})
        self.assertEqual(points(season([undone, late])), {"alice": 10})


class ReviewTests(unittest.TestCase):
    def test_what_counts(self):
        result = season([
            pull(1, merged=None, coAuthors=["helper"], reviews=[
                review("alice"), review("helper"), review("empty", body=False), review("talker", kind="comment"),
                review("bob"), review("bob"), review("boss"), review("carol"), review("dave")]),
        ], maintainers=["Boss"])
        self.assertEqual(points(result), {"bob": 4, "carol": 4})  # dave is the third contributor
        self.assertEqual([(r["username"], r["points"]) for r in result["maintainers"]], [("boss", 4)])

    def test_same_pair_once_a_week(self):
        result = season([
            pull(1, merged=None, reviews=[review("bob", "2027-01-04T10:00:00Z")]),
            pull(2, merged=None, reviews=[review("bob", "2027-01-06T10:00:00Z")]),
            pull(3, merged=None, reviews=[review("bob", "2027-01-11T10:00:00Z")]),
            pull(4, "zed", merged=None, reviews=[review("bob", "2027-01-06T10:00:00Z")]),
        ])
        self.assertEqual(points(result), {"bob": 12})


class IssueAndListTests(unittest.TestCase):
    def test_only_accepted_issues(self):
        def issue(number, accepted="2027-01-05T10:00:00Z", closed=None, closer=None):
            return {"number": number, "user": user("alice"), "accepted_at": accepted, "closed_at": closed,
                    "closed_by": user(closer) if closer else None}
        result = season(issues=[issue(n) for n in range(1, 5)] + [
            issue(10, None, "2027-01-06T10:00:00Z", "bob"),
            issue(11, "2026-12-20T10:00:00Z", "2027-01-06T10:00:00Z", "bob"),
            issue(12, "2026-12-20T10:00:00Z", "2027-01-06T10:00:00Z", "owasp-blt-actions")])
        self.assertEqual(points(result), {"alice": 6, "bob": 3})

    def test_weights_ranks_aliases_and_removals(self):
        pulls = [pull(1, "Ann"), pull(2, "ann-alt"), pull(3, "bob"), pull(4, "cheat"),
                 pull(5, "dee", merged="2027-01-03T10:00:00Z")]
        result = season(pulls, weights={"merged": 5}, aliases={"ann-alt": "ann"}, excludePeople={"cheat": "alts"})
        self.assertEqual([(r["rank"], r["username"], r["points"]) for r in result["standings"]],
                         [(1, "Ann", 10), (2, "dee", 5), (3, "bob", 5)])  # dee got there first
        self.assertEqual(result["removed"], [{"username": "cheat", "reason": "alts"}])
        self.assertEqual(result["weights"]["reviews"], 4)


class SourceTests(unittest.TestCase):
    def test_code_lines(self):
        patch = ("diff --git a/x/a.py b/x/a.py\n--- a/x/a.py\n+++ b/x/a.py\n@@ -1,3 +1,3 @@\n-old\n+new\n-  same\n+    same\n"
                 "diff --git a/x/README.md b/x/README.md\n--- a/x/README.md\n+++ b/x/README.md\n@@ -1 +1,2 @@\n+doc\n+doc\n"
                 "diff --git a/x/package-lock.json b/x/package-lock.json\n@@ -1 +1 @@\n+lock\n"
                 "diff --git a/x/b.py b/x/c.py\nsimilarity index 100%\nrename from x/b.py\nrename to x/c.py\n")
        self.assertEqual(fm.code_lines(patch), 2)

    def test_issue_triage_and_closer(self):
        def event(kind, name, ts, **extra):
            return {"type": kind, "authorName": name, "author": name.lower(), "ts": ts, **extra}
        raw = {"number": 1, "status": "closed", "createdAt": 1798800000000, "updatedAt": 1798900000000, "events": [
            event("comment", "Mallory", 1798800001000, triage="accepted"),
            event("comment", "ForkBot", 1798800002000, triage="accepted"),
            event("status", "bob", 1798800003000, status="closed")]}
        record = fm.normalize_issue(raw, "https://git.example/BLT", "https://git.example")
        self.assertEqual(record["accepted_at"], fm.ms_to_iso(1798800002000))
        self.assertEqual(record["closed_at"], fm.ms_to_iso(1798800003000))
        self.assertEqual(record["closed_by"]["login"], "bob")

    def test_refresh_continues_until_the_list_is_final(self):
        hackathon = {"endTime": "2027-03-31T23:59:59Z"}
        self.assertEqual(fetch_stats.refresh_until(hackathon), "2027-03-31T23:59:59Z")
        hackathon["season"] = {"finalAt": "2027-04-15T12:00:00Z"}
        self.assertEqual(fetch_stats.refresh_until(hackathon), "2027-04-15T12:00:00Z")


if __name__ == "__main__":
    unittest.main()
