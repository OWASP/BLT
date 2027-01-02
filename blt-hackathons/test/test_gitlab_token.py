"""The GitLab token only goes to the server it belongs to."""

import io
import sys
import unittest
from pathlib import Path
from unittest import mock
from urllib.request import HTTPRedirectHandler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fetch_stats  # noqa: E402


class GitlabTokenTest(unittest.TestCase):
    def request_for(self, url, **env):
        with mock.patch.dict("os.environ", env), mock.patch.object(
            fetch_stats, "urlopen", return_value=io.BytesIO(b"{}")
        ) as opened:
            fetch_stats.make_gitlab_request(url, "secret")
        return opened.call_args.args[0]

    def test_token_goes_to_the_configured_server_only(self):
        sent = self.request_for("https://gitlab.com/api/v4/projects/1")
        self.assertEqual(sent.get_header("Private-token"), "secret")
        for url in (
            "https://evil.example/api/v4/projects/1",
            "http://gitlab.com/api/v4/projects/1",
            "https://gitlab.com.evil.example/api/v4",
            "https://gitlab.com@evil.example/api/v4",
            "https://gitlab.com:8443/api/v4",
        ):
            self.assertFalse(self.request_for(url).has_header("Private-token"), url)

    def test_another_server_can_own_the_token(self):
        env = {"GITLAB_TOKEN_URL": "https://git.example.org/"}
        self.assertTrue(self.request_for("https://git.example.org/api/v4/x", **env).has_header("Private-token"))
        self.assertFalse(self.request_for("https://gitlab.com/api/v4/x", **env).has_header("Private-token"))

    def test_a_redirect_does_not_carry_the_token(self):
        request = self.request_for("https://gitlab.com/api/v4/projects/1")
        moved = HTTPRedirectHandler().redirect_request(request, None, 302, "Found", {}, "https://evil.example/")
        self.assertFalse(moved.has_header("Private-token"))


if __name__ == "__main__":
    unittest.main()
