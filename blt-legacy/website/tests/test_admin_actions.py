import os
from unittest.mock import MagicMock, patch

from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase

from website.admin import SlackBotActivityAdmin, backfill_slack_usernames
from website.models import Integration, Organization, SlackBotActivity, SlackIntegration


class BackfillSlackUsernamesTests(TestCase):
    """Tests for the backfill_slack_usernames admin action."""

    def setUp(self):
        """Set up test data."""
        self.site = AdminSite()
        self.admin = SlackBotActivityAdmin(SlackBotActivity, self.site)
        self.factory = RequestFactory()
        self.user = User.objects.create_superuser(username="admin", email="admin@test.com", password="password")

        # Create organization and integration
        self.organization = Organization.objects.create(name="Test Org", url="https://test.org")
        self.integration = Integration.objects.create(organization=self.organization)

    def test_backfill_updates_missing_usernames(self):
        """Test that backfill updates records with missing usernames."""
        # Create test activities
        activity1 = SlackBotActivity.objects.create(
            workspace_id="T04T40NHX",  # OWASP workspace
            workspace_name="OWASP",
            activity_type="team_join",
            user_id="U123456",
            username=None,  # Missing username
        )
        activity2 = SlackBotActivity.objects.create(
            workspace_id="T04T40NHX",
            workspace_name="OWASP",
            activity_type="command",
            user_id="U789012",
            username=None,  # Missing username
        )
        activity3 = SlackBotActivity.objects.create(
            workspace_id="T04T40NHX",
            workspace_name="OWASP",
            activity_type="message",
            user_id="U345678",
            username="Existing User",  # Already has username
        )

        # Mock the get_slack_username function - return username based on user_id
        def mock_username_lookup(client, user_id):
            username_map = {"U123456": "John Doe", "U789012": "Jane Smith"}
            return username_map.get(user_id)

        with patch("website.views.slack_handlers.get_slack_username") as mock_get_username:
            mock_get_username.side_effect = mock_username_lookup

            # Mock WebClient
            with patch("slack_sdk.web.WebClient") as mock_webclient:
                mock_client = MagicMock()
                mock_webclient.return_value = mock_client

                # Mock environment variable
                with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "test-token"}):
                    request = self.factory.get("/admin/")
                    request.user = self.user
                    request._messages = MagicMock()

                    queryset = SlackBotActivity.objects.all()
                    backfill_slack_usernames(self.admin, request, queryset)

        # Refresh from database
        activity1.refresh_from_db()
        activity2.refresh_from_db()
        activity3.refresh_from_db()

        # Check results
        self.assertEqual(activity1.username, "John Doe")
        self.assertEqual(activity2.username, "Jane Smith")
        self.assertEqual(activity3.username, "Existing User")  # Should not change

    def test_backfill_with_custom_workspace(self):
        """Test backfill with custom workspace integration."""
        # Create a custom workspace integration
        slack_integration = SlackIntegration.objects.create(
            integration=self.integration,
            workspace_name="T12345678",  # Custom workspace ID
            bot_access_token="xoxb-custom-token",
        )

        activity = SlackBotActivity.objects.create(
            workspace_id="T12345678",
            workspace_name="Custom Workspace",
            activity_type="team_join",
            user_id="U111222",
            username=None,
        )

        with patch("website.views.slack_handlers.get_slack_username") as mock_get_username:
            mock_get_username.return_value = "Custom User"

            with patch("slack_sdk.web.WebClient") as mock_webclient:
                mock_client = MagicMock()
                mock_webclient.return_value = mock_client

                request = self.factory.get("/admin/")
                request.user = self.user
                request._messages = MagicMock()

                queryset = SlackBotActivity.objects.filter(id=activity.id)
                backfill_slack_usernames(self.admin, request, queryset)

        activity.refresh_from_db()
        self.assertEqual(activity.username, "Custom User")

    def test_backfill_skips_records_without_user_id(self):
        """Test that backfill skips records without user_id."""
        activity = SlackBotActivity.objects.create(
            workspace_id="T04T40NHX",
            workspace_name="OWASP",
            activity_type="error",
            user_id=None,  # No user_id
            username=None,
        )

        with patch("website.views.slack_handlers.get_slack_username") as mock_get_username:
            with patch("slack_sdk.web.WebClient"):
                with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "test-token"}):
                    request = self.factory.get("/admin/")
                    request.user = self.user
                    request._messages = MagicMock()

                    queryset = SlackBotActivity.objects.filter(id=activity.id)
                    backfill_slack_usernames(self.admin, request, queryset)

        activity.refresh_from_db()
        self.assertIsNone(activity.username)
        # Should not call get_slack_username for records without user_id
        mock_get_username.assert_not_called()

    def test_backfill_handles_missing_integration(self):
        """Test that backfill handles missing integration gracefully."""
        activity = SlackBotActivity.objects.create(
            workspace_id="T99999999",  # Non-existent workspace
            workspace_name="Unknown Workspace",
            activity_type="command",
            user_id="U123456",
            username=None,
        )

        with patch("website.views.slack_handlers.get_slack_username") as mock_get_username:
            with patch("slack_sdk.web.WebClient"):
                request = self.factory.get("/admin/")
                request.user = self.user
                request._messages = MagicMock()

                queryset = SlackBotActivity.objects.filter(id=activity.id)
                backfill_slack_usernames(self.admin, request, queryset)

        activity.refresh_from_db()
        # Should remain None since workspace not found and not OWASP
        self.assertIsNone(activity.username)

    def test_backfill_handles_api_errors(self):
        """Test that backfill handles Slack API errors gracefully."""
        activity = SlackBotActivity.objects.create(
            workspace_id="T04T40NHX",
            workspace_name="OWASP",
            activity_type="team_join",
            user_id="U123456",
            username=None,
        )

        with patch("website.views.slack_handlers.get_slack_username") as mock_get_username:
            mock_get_username.side_effect = Exception("API Error")

            with patch("slack_sdk.web.WebClient"):
                with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "test-token"}):
                    request = self.factory.get("/admin/")
                    request.user = self.user
                    request._messages = MagicMock()

                    queryset = SlackBotActivity.objects.filter(id=activity.id)
                    backfill_slack_usernames(self.admin, request, queryset)

        activity.refresh_from_db()
        # Should remain None due to error
        self.assertIsNone(activity.username)


class OrganizationAdminsUrlIconTest(TestCase):
    """Tests for OrganizationAdmins.get_url_icon and QueueAdmin.url_link."""

    def setUp(self):
        from django.contrib import admin as django_admin
        from website.admin import OrganizationAdmins, QueueAdmin
        from website.models import Organization, Queue

        self.org_admin = OrganizationAdmins(Organization, django_admin.site)
        self.queue_admin = QueueAdmin(Queue, django_admin.site)

    def test_valid_https_and_http_urls(self):
        from types import SimpleNamespace
        from django.utils.safestring import SafeString

        html_https = self.org_admin.get_url_icon(SimpleNamespace(url="https://example.com/path"))
        self.assertIsInstance(html_https, SafeString)
        self.assertHTMLEqual(
            html_https,
            '<a href="https://example.com" target="_blank" rel="noopener noreferrer">'
            '<i class="fas fa-external-link-alt"></i></a>',
        )

        html_http = self.org_admin.get_url_icon(SimpleNamespace(url="http://example.org:8080/test"))
        self.assertIsInstance(html_http, SafeString)
        self.assertHTMLEqual(
            html_http,
            '<a href="http://example.org:8080" target="_blank" rel="noopener noreferrer">'
            '<i class="fas fa-external-link-alt"></i></a>',
        )

    def test_escapes_xss_payload_in_netloc(self):
        from types import SimpleNamespace
        from bs4 import BeautifulSoup

        for payload in (
            'https://example.com" onmouseover="alert(1)/',
            'https://example.com"><script>alert(1)</script>',
        ):
            html = self.org_admin.get_url_icon(SimpleNamespace(url=payload))
            soup = BeautifulSoup(html, "html.parser")
            anchor = soup.find("a")
            self.assertIsNotNone(anchor)
            self.assertEqual(set(anchor.attrs), {"href", "target", "rel"})
            self.assertNotIn("onmouseover", anchor.attrs)
            self.assertIsNone(soup.find("script"))

    def test_rejects_non_http_schemes_and_malformed_urls(self):
        from types import SimpleNamespace

        for bad_url in (
            "javascript:alert(1)",
            "ftp://example.com",
            "data:text/html,<script>alert(1)</script>",
            "vbscript:msgbox(1)",
            "//evil.com/x",
            "https:///nohost",
            "https:example.com",
            "http://[::1",
            "https://user:pass@example.com",
            "",
            None,
        ):
            self.assertEqual(self.org_admin.get_url_icon(SimpleNamespace(url=bad_url)), "")

    def test_accepts_uppercase_scheme(self):
        from types import SimpleNamespace

        html = self.org_admin.get_url_icon(SimpleNamespace(url="HTTPS://example.com/path"))
        self.assertIn('href="https://example.com"', html)

    def test_queue_admin_url_link_validates_scheme_and_rel(self):
        from types import SimpleNamespace
        from bs4 import BeautifulSoup
        from django.utils.safestring import SafeString

        self.assertEqual(self.queue_admin.url_link(SimpleNamespace(url="javascript:alert(1)")), "-")
        self.assertEqual(self.queue_admin.url_link(SimpleNamespace(url="http://[::1")), "-")
        self.assertEqual(self.queue_admin.url_link(SimpleNamespace(url="https://user:pass@example.com")), "-")
        self.assertEqual(self.queue_admin.url_link(SimpleNamespace(url=None)), "-")

        xss_html = self.queue_admin.url_link(
            SimpleNamespace(url='https://example.com" onmouseover="alert(1)/')
        )
        soup = BeautifulSoup(xss_html, "html.parser")
        anchor = soup.find("a")
        self.assertIsNotNone(anchor)
        self.assertEqual(set(anchor.attrs), {"href", "target", "rel"})
        self.assertNotIn("onmouseover", anchor.attrs)

        html = self.queue_admin.url_link(SimpleNamespace(url="https://example.com/q"))
        self.assertIsInstance(html, SafeString)
        self.assertHTMLEqual(
            html,
            '<a href="https://example.com/q" target="_blank" rel="noopener noreferrer">View</a>',
        )
