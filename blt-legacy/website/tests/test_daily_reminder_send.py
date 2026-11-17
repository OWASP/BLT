"""
Regression tests for send_test_reminder (#237 follow-up).

The test-reminder button builds and sends an EmailMultiAlternatives. These
tests cover the two robustness fixes requested in review:

- a user with no email address gets a clear error and no send is attempted
- a send failure is logged (with traceback) instead of being swallowed silently

plus the happy path, so the email is still delivered when things are fine.
"""

from unittest import mock

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core import mail
from django.test import TestCase
from django.urls import reverse


class SendTestReminderTests(TestCase):
    def setUp(self):
        self.url = reverse("send_test_reminder")

    def _messages(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]

    def test_user_without_email_gets_error_and_no_mail_sent(self):
        """No email on the account -> clear error, nothing sent."""
        user = User.objects.create_user(username="noemail", email="")
        self.client.force_login(user)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 0)
        self.assertTrue(any("email address" in m.lower() for m in self._messages(response)))

    def test_successful_send_delivers_one_email(self):
        """With a valid email the test reminder is delivered."""
        user = User.objects.create_user(username="hasemail", email="user@example.com")
        self.client.force_login(user)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["user@example.com"])

    def test_send_failure_is_logged(self):
        """A failure during send is logged with traceback, not swallowed silently."""
        user = User.objects.create_user(username="failuser", email="fail@example.com")
        self.client.force_login(user)

        with mock.patch(
            "website.views.daily_reminders.EmailMultiAlternatives.send",
            side_effect=Exception("smtp down"),
        ):
            with self.assertLogs("website.views.daily_reminders", level="ERROR") as logs:
                response = self.client.post(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 0)
        self.assertTrue(any("Failed to send test reminder" in line for line in logs.output))
        self.assertTrue(any("failed" in m.lower() for m in self._messages(response)))
