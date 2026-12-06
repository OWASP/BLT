"""Tests for OWASPComplianceChecker (offline: GitHub API is mocked).

Covers:
    1. Score reset — repeated calls on one instance produce identical scores
    2. URL parsing — incomplete URLs error; www prefix and trailing slash work
    3. Website check — non-GitHub URL executes website compliance via mock HTTP
    4. Error handling — 404, 403 rate-limit, and generic exceptions handled
    5. Category evaluation — all 10 OWASP categories evaluated and scored
    6. Score arithmetic — category scores sum to total, percentage matches
"""

import datetime
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Ensure blt-owasp-wich is importable from any working directory.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from github import GithubException  # noqa: E402
from compliance_checker import OWASPComplianceChecker  # noqa: E402


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------

def _content(name, path="", kind="file", body=b""):
    """Lightweight stand-in for github.ContentFile.ContentFile."""
    obj = MagicMock()
    obj.name = name
    obj.path = path or name
    obj.type = kind
    obj.decoded_content = body
    return obj


def _paginated(total):
    """Return a mock with .totalCount (milestones, collaborators, etc.)."""
    p = MagicMock()
    p.totalCount = total
    return p


def _fake_repo(name="test-project"):
    """Build a mock PyGithub Repository satisfying all checker methods."""
    repo = MagicMock()
    repo.name = name
    repo.open_issues_count = 5

    now = datetime.datetime.now(datetime.timezone.utc)
    repo.updated_at = now
    repo.pushed_at = now
    repo.has_wiki = True
    repo.has_discussions = True

    license_obj = MagicMock()
    license_obj.name = "Apache License 2.0"
    repo.license = license_obj
    repo.get_license.return_value = license_obj

    readme_text = (
        b"# OWASP Test Project\n\n"
        b"## About\nProject goal and overview.\n\n"
        b"## Installation\nSetup guide.\n\n"
        b"## Usage\nExample usage.\n"
    )
    readme = _content("README.md", body=readme_text)
    repo.get_readme.return_value = readme

    repo.get_milestones.return_value = _paginated(2)
    repo.get_collaborators.return_value = _paginated(3)
    repo.get_releases.return_value = _paginated(2)
    repo.get_tags.return_value = _paginated(4)

    commit = MagicMock()
    commit.commit.message = "feat: initial commit"
    repo.get_commits.return_value = [commit]

    known_files = {
        "CONTRIBUTING.md": _content("CONTRIBUTING.md", body=b"Guide"),
        "CODE_OF_CONDUCT.md": _content("CODE_OF_CONDUCT.md", body=b"CoC"),
        "SECURITY.md": _content("SECURITY.md", body=b"Policy"),
        "CHANGELOG.md": _content("CHANGELOG.md", body=b"Log"),
        "FAQ.md": _content("FAQ.md", body=b"FAQ"),
        "ROADMAP.md": _content("ROADMAP.md", body=b"Roadmap"),
        "scripts/README.md": _content(
            "README.md", "scripts/README.md", body=b"Docs"
        ),
        ".eslintrc": _content(".eslintrc", body=b"{}"),
        "openapi.yaml": _content("openapi.yaml", body=b"openapi: 3.0.0"),
    }
    root_items = [
        _content("src", "src", "dir"),
        _content("tests", "tests", "dir"),
        _content("docs", "docs", "dir"),
        _content(".github", ".github", "dir"),
        _content("main.py", body=b"# Code comment\nprint('hello')\n"),
    ]
    dir_stubs = {"docs", "api-docs", ".github/workflows", "tests", "src"}

    def get_contents(path):
        if path == "":
            return root_items
        if path in known_files:
            return known_files[path]
        if path in dir_stubs:
            return [_content("dummy", f"{path}/dummy")]
        raise GithubException(404, {"message": f"Not found: {path}"}, None)

    repo.get_contents = get_contents
    return repo


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestScoreReset(unittest.TestCase):
    """check_compliance must start from zero on every call."""

    def test_consecutive_calls_produce_identical_scores(self):
        checker = OWASPComplianceChecker()
        self.assertEqual(checker.current_score, 0)
        repo = _fake_repo()
        url = "https://github.com/OWASP/project"
        with patch.object(
            checker.github_client, "get_repo", return_value=repo
        ):
            first = checker.check_compliance(url)
            second = checker.check_compliance(url)
        self.assertGreater(first["score"], 0)
        self.assertEqual(first["score"], second["score"])
        self.assertEqual(first["percentage"], second["percentage"])
        self.assertEqual(checker.current_score, first["score"])


class TestURLParsing(unittest.TestCase):
    """URL validation and routing: GitHub vs website, complete vs partial."""

    def test_incomplete_github_url_returns_error(self):
        checker = OWASPComplianceChecker()
        with patch.object(
            checker.github_client,
            "get_repo",
            side_effect=AssertionError("get_repo must not be called"),
        ) as mock_get:
            for url in (
                "https://github.com",
                "https://github.com/",
                "https://github.com/OWASP",
                "https://github.com/OWASP/",
            ):
                with self.subTest(url=url):
                    result = checker.check_compliance(url)
                    self.assertIn("error", result)
                    self.assertEqual(result["score"], 0)
                    mock_get.assert_not_called()

    def test_valid_github_url_with_trailing_slash(self):
        checker = OWASPComplianceChecker()
        repo = _fake_repo()
        url = "https://github.com/OWASP/project/"
        with patch.object(
            checker.github_client, "get_repo", return_value=repo
        ) as mock_get:
            result = checker.check_compliance(url)
        mock_get.assert_called_once_with("OWASP/project")
        self.assertNotIn("error", result)

    def test_non_github_url_triggers_website_check(self):
        checker = OWASPComplianceChecker()
        mock_resp = MagicMock()
        mock_resp.text = (
            "<html><body><h1>OWASP Security Project</h1></body></html>"
        )
        with patch(
            "compliance_checker.requests.get", return_value=mock_resp
        ) as mock_get:
            result = checker.check_compliance("https://owasp.org/project")
        mock_get.assert_called_once_with(
            "https://owasp.org/project",
            timeout=10,
            verify=True,
            allow_redirects=False,
        )
        self.assertEqual(result["url"], "https://owasp.org/project")
        self.assertIn("Website Compliance", result["categories"])
        self.assertEqual(result["score"], 10)
        self.assertIn("note", result)
        self.assertNotIn("error", result)

    def test_www_github_com_treated_as_github(self):
        checker = OWASPComplianceChecker()
        repo = _fake_repo()
        url = "https://www.github.com/OWASP/project"
        with patch.object(
            checker.github_client, "get_repo", return_value=repo
        ) as mock_get:
            checker.check_compliance(url)
        mock_get.assert_called_once_with("OWASP/project")


class TestErrorHandling(unittest.TestCase):
    """Errors from GitHub or the network must not crash; recorded in error."""

    def test_github_404_recorded_in_results(self):
        checker = OWASPComplianceChecker()
        with patch.object(
            checker.github_client,
            "get_repo",
            side_effect=GithubException(404, {"message": "Not Found"}, None),
        ):
            result = checker.check_compliance("https://github.com/ghost/gone")
        self.assertIn("error", result)
        self.assertIn("Failed to fetch repository", result["error"])
        self.assertEqual(result["score"], 0)

    def test_github_403_mentions_rate_limit(self):
        checker = OWASPComplianceChecker()
        with patch.object(
            checker.github_client,
            "get_repo",
            side_effect=GithubException(403, {"message": "rate limit"}, None),
        ):
            result = checker.check_compliance("https://github.com/a/b")
        self.assertIn("rate limit", result["error"].lower())

    def test_unexpected_exception_caught(self):
        checker = OWASPComplianceChecker()
        with patch.object(
            checker.github_client,
            "get_repo",
            side_effect=ConnectionError("DNS lookup failed"),
        ):
            result = checker.check_compliance("https://github.com/a/b")
        self.assertIn("error", result)
        self.assertIn("ConnectionError", result["error"])
        self.assertEqual(result["score"], 0)


class TestFullComplianceRun(unittest.TestCase):
    """End-to-end run with a mock repo: structure, counts, arithmetic."""

    def setUp(self):
        self.checker = OWASPComplianceChecker()
        self.repo = _fake_repo()
        url = "https://github.com/OWASP/project"
        with patch.object(
            self.checker.github_client, "get_repo", return_value=self.repo
        ):
            self.result = self.checker.check_compliance(url)

    def test_all_ten_categories_present(self):
        expected = [
            "General Compliance & Governance",
            "Documentation & Usability",
            "Code Quality & Best Practices",
            "Security & OWASP Compliance",
            "CI/CD & DevSecOps",
            "Testing & Validation",
            "Performance & Scalability",
            "Logging & Monitoring",
            "Community & Support",
            "Legal & Compliance",
        ]
        for name in expected:
            self.assertIn(name, self.result["categories"], f"missing: {name}")
            checks = self.result["categories"][name]["checks"]
            self.assertGreater(len(checks), 0)

    def test_category_scores_sum_to_total(self):
        cat_total = sum(c["score"] for c in self.result["categories"].values())
        self.assertEqual(cat_total, 93)
        self.assertEqual(self.result["score"], 93)

    def test_percentage_matches_score_over_max(self):
        expected_pct = round(
            (self.result["score"] / self.result["max_score"]) * 100, 2
        )
        self.assertEqual(expected_pct, 93.0)
        self.assertEqual(self.result["percentage"], 93.0)

    def test_result_metadata(self):
        self.assertEqual(self.result["max_score"], 100)
        self.assertEqual(
            self.result["url"], "https://github.com/OWASP/project"
        )
        self.assertNotIn("error", self.result)

    def test_exact_score_and_failed_checks(self):
        failed = {
            check["name"]
            for category in self.result["categories"].values()
            for check in category["checks"]
            if not check["passed"]
        }
        self.assertEqual(failed, {
            "Dependency scanning configured",
            "Automated fuzz testing",
            "Load testing performed",
            "Monitoring integration",
            "Alerts configured",
            "Incident response playbook",
            "Users informed of data collection",
        })
        self.assertEqual(self.result["score"], 93)
        self.assertEqual(self.result["percentage"], 93.0)


if __name__ == "__main__":
    unittest.main()
