"""Regression tests for scripts/fetch_open_work.py (no network, no pip deps).

#230: fetch() logged an unreadable repository with `resp.status_code`, but `resp` is a local of
query() and out of scope in fetch(). A 401/403 body (bad token / rate limit) has neither `data`
nor `errors`, so it reached that branch and raised NameError, crashing the whole crawl. The fix
threads the HTTP status through query() so fetch() can name the real cause and keep going.
"""
import io
import os
import sys
import types
import unittest
from contextlib import redirect_stdout

# fetch_open_work imports `requests` at module load. Provide a minimal stub so these tests have no
# network dependency and need nothing pip-installed; the real one is used if it happens to be present.
if "requests" not in sys.modules:
    _requests = types.ModuleType("requests")
    _requests.RequestException = type("RequestException", (Exception,), {})
    _requests.Session = object
    sys.modules["requests"] = _requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import fetch_open_work as f  # noqa: E402


class FetchOpenWorkTest(unittest.TestCase):
    def _fetch(self, query_result):
        f.query = lambda *a, **k: query_result
        out = io.StringIO()
        with redirect_stdout(out):
            items = f.fetch("owasp/BLT", "issues")
        return items, out.getvalue()

    def test_unreadable_repo_does_not_crash_and_names_the_http_status(self):
        # A 401 body has neither data nor errors. Before the fix this raised NameError('resp');
        # now it must log, name the status (not the repository), and return [].
        items, out = self._fetch((401, {"message": "Bad credentials"}))
        self.assertEqual(items, [])
        self.assertIn("HTTP 401", out)

    def test_rate_limited_403_names_the_status(self):
        items, out = self._fetch((403, {"message": "API rate limit exceeded"}))
        self.assertEqual(items, [])
        self.assertIn("HTTP 403", out)

    def test_graphql_errors_are_still_reported(self):
        # A 200 with a GraphQL errors array (e.g. NOT_FOUND) must still show the errors, not the status.
        items, out = self._fetch((200, {"errors": [{"type": "NOT_FOUND", "message": "Could not resolve"}]}))
        self.assertEqual(items, [])
        self.assertIn("NOT_FOUND", out)

    def test_repeated_failure_returns_what_was_read(self):
        items, out = self._fetch((None, None))
        self.assertEqual(items, [])
        self.assertIn("GitHub kept failing", out)


if __name__ == "__main__":
    unittest.main()
