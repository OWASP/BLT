"""Tests for HTML sanitization in GitHub issue views (replacing bleach with nh3).

Verifies that:
- Malicious payloads (<script>, <style>, and their contents) are completely removed.
- Disallowed tags (e.g. <img>) are stripped entirely.
- Disallowed attributes (onclick, onerror) are stripped from allowed tags.
- Disallowed URL schemes (javascript:, data:, ftp:) are stripped from href.
- Allowed schemes (http, https, mailto) and safe HTML are preserved.
- Reverse-tabnabbing protection (rel="noopener noreferrer") is automatically enforced on all links.
"""

from decimal import Decimal
from unittest.mock import patch

from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from website.models import GitHubIssue, Repo
from website.views.issue import GitHubIssueDetailView, GitHubIssuesView


class GitHubIssueSanitizerTests(TestCase):
    """Ensure HTML sanitization rules are strictly enforced across issue views:
    disallowed tags (<img>), tag contents (<script>, <style>), attributes (onclick, onerror),
    and URL schemes (javascript:, data:, ftp:) are removed, while safe HTML is preserved.
    """

    @classmethod
    def setUpTestData(cls):
        cls.repo = Repo.objects.create(
            name="blt",
            slug="owasp-blt",
            repo_url="https://github.com/OWASP-BLT/BLT",
        )
        cls.factory = RequestFactory()

    def _create_issue(self, issue_id, body):
        return GitHubIssue.objects.create(
            issue_id=issue_id,
            title=f"Sanitization Test {issue_id}",
            body=body,
            state="open",
            type="issue",
            created_at=timezone.now(),
            updated_at=timezone.now(),
            url=f"https://github.com/OWASP-BLT/BLT/issues/{issue_id}",
            repo=self.repo,
            p2p_amount_usd=Decimal("10.00"),
        )

    def _render_list_view(self, issue):
        request = self.factory.get(reverse("github_issues"))
        view = GitHubIssuesView()
        view.setup(request)
        view.object_list = [issue]
        context = view.get_context_data(object_list=[issue])
        return str(context["object_list"][0].body_html)

    def _render_detail_view(self, issue):
        request = self.factory.get(reverse("github_issue_detail", kwargs={"pk": issue.pk}))
        view = GitHubIssueDetailView()
        view.setup(request, pk=issue.pk)
        view.object = issue
        with patch.object(GitHubIssue, "get_comments", return_value=[]):
            context = view.get_context_data(object=issue)
        return str(context["issue"].body_html)

    def test_github_issues_view_sanitizes_malicious_payloads(self):
        """GitHubIssuesView must strip scripts, styles, disallowed tags (<img>), attributes, and schemes."""
        malicious_body = (
            "# Issue Title\n\n"
            "<script>alert('xss')</script>\n"
            "<p>Safe paragraph text</p>\n"
            '<a href="javascript:alert(2)">Malicious javascript link</a>\n'
            '<a href="https://owasp.org" title="OWASP">Valid link</a>\n'
            '<img src="https://example.com/pic.png">\n'
        )
        issue = self._create_issue(4201, malicious_body)
        body_html = self._render_list_view(issue)

        self.assertNotIn("<script", body_html)
        self.assertNotIn("alert('xss')", body_html)
        self.assertNotIn("<img", body_html)
        self.assertNotIn('href="javascript:', body_html)
        self.assertIn("Safe paragraph text", body_html)
        self.assertIn("<p", body_html)
        self.assertIn('href="https://owasp.org"', body_html)
        self.assertIn('title="OWASP"', body_html)
        self.assertIn("Valid link", body_html)

    def test_github_issue_detail_view_sanitizes_malicious_payloads(self):
        """GitHubIssueDetailView must strip scripts, styles, disallowed tags (<img>), attributes, and schemes."""
        malicious_body = (
            "## Detail Section\n\n"
            "<script>alert('detail_xss')</script>\n"
            "<p>Detail safe paragraph</p>\n"
            '<a href="javascript:void(0)">Detail javascript link</a>\n'
            '<a href="https://git.owaspblt.org" title="Forge">Forge Link</a>\n'
            '<img src="x">\n'
        )
        issue = self._create_issue(4202, malicious_body)
        body_html = self._render_detail_view(issue)

        self.assertNotIn("<script", body_html)
        self.assertNotIn("alert('detail_xss')", body_html)
        self.assertNotIn("<img", body_html)
        self.assertNotIn('href="javascript:', body_html)
        self.assertIn("Detail safe paragraph", body_html)
        self.assertIn("<p", body_html)
        self.assertIn('href="https://git.owaspblt.org"', body_html)
        self.assertIn('title="Forge"', body_html)
        self.assertIn("Forge Link", body_html)

    def test_clean_content_tags_removes_script_and_style_bodies(self):
        """Script and style tags must have their contents deleted, not just the tags stripped."""
        body = (
            "<script>var secret = 'malicious_code'; alert(secret);</script>\n"
            "<style>body { background-color: red !important; }</style>\n"
            "<p>Legitimate text</p>"
        )
        issue = self._create_issue(4203, body)
        body_html = self._render_detail_view(issue)

        self.assertNotIn("<script", body_html)
        self.assertNotIn("malicious_code", body_html)
        self.assertNotIn("<style", body_html)
        self.assertNotIn("background-color", body_html)
        self.assertIn("Legitimate text", body_html)
        self.assertIn("<p", body_html)

    def test_disallowed_attributes_stripped_from_allowed_tags(self):
        """Disallowed attributes (e.g. onclick=, onerror=) must be stripped from allowed tags."""
        body = (
            '<a href="https://example.com/click" onclick="alert(\'clicked\')">Click Link</a>\n'
            '<a href="https://example.com/error" onerror="alert(\'error\')">Error Link</a>\n'
            '<p onmouseover="alert(\'hover\')">Hover Paragraph</p>'
        )
        issue = self._create_issue(4204, body)
        body_html = self._render_detail_view(issue)

        # Disallowed attributes must be stripped
        self.assertNotIn("onclick", body_html)
        self.assertNotIn("onerror", body_html)
        self.assertNotIn("onmouseover", body_html)

        # Allowed tags and attributes must survive
        self.assertIn('href="https://example.com/click"', body_html)
        self.assertIn("Click Link", body_html)
        self.assertIn('href="https://example.com/error"', body_html)
        self.assertIn("Error Link", body_html)
        self.assertIn("Hover Paragraph", body_html)
        self.assertIn("<p", body_html)

    def test_url_schemes_enforced_and_data_uri_stripped(self):
        """url_schemes must allow only http, https, mailto and strip data:, javascript:, ftp: from href."""
        body = (
            '<a href="data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==">Data XSS</a>\n'
            '<a href="javascript:alert(\'js\')">JS XSS</a>\n'
            '<a href="ftp://files.example.com/dl">FTP link</a>\n'
            '<a href="https://secure.example.com">HTTPS link</a>\n'
            '<a href="http://insecure.example.com">HTTP link</a>\n'
            '<a href="mailto:support@owasp.org">Mail link</a>\n'
            '<p>Legitimate discussion of metadata: and data: analysis.</p>'
        )
        issue = self._create_issue(4205, body)
        body_html = self._render_detail_view(issue)

        # Disallowed schemes must be stripped from href attributes (does not false-fail on text)
        self.assertNotIn('href="data:', body_html)
        self.assertNotIn('href="javascript:', body_html)
        self.assertNotIn('href="ftp:', body_html)

        # Prose containing "data:" must survive unharmed
        self.assertIn("metadata: and data: analysis", body_html)
        self.assertIn("Data XSS", body_html)
        self.assertIn("JS XSS", body_html)
        self.assertIn("FTP link", body_html)

        # Allowed schemes must survive in href
        self.assertIn('href="https://secure.example.com"', body_html)
        self.assertIn('href="http://insecure.example.com"', body_html)
        self.assertIn('href="mailto:support@owasp.org"', body_html)

    def test_rel_noopener_noreferrer_added_for_reverse_tabnabbing_protection(self):
        """All links must receive rel=\"noopener noreferrer\", overriding any attacker rel=\"opener\"."""
        body = (
            '<a href="https://owasp.org" rel="opener">Link with opener attempt</a>\n'
            '<a href="https://example.com" title="Example">Standard Link</a>'
        )
        issue = self._create_issue(4206, body)
        body_html = self._render_detail_view(issue)

        # Attacker's rel="opener" must be stripped/replaced
        self.assertNotIn('rel="opener"', body_html)

        # Every anchor link must have rel="noopener noreferrer"
        a_count = body_html.count("<a ")
        rel_count = body_html.count('rel="noopener noreferrer"')
        self.assertEqual(a_count, 2)
        self.assertEqual(a_count, rel_count)

        # Safe attributes and text preserved
        self.assertIn('href="https://owasp.org"', body_html)
        self.assertIn('href="https://example.com"', body_html)
        self.assertIn('title="Example"', body_html)
        self.assertIn("Link with opener attempt", body_html)
        self.assertIn("Standard Link", body_html)
