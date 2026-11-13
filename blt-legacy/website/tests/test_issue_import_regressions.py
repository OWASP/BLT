"""Regression tests for the two missing imports in website/views/issue.py
(fixes #239 and #240).

#239 — ``GithubIssueView.dispatch`` queries ``SocialToken``; before it was
imported, every request to the view raised
``NameError: name 'SocialToken' is not defined``.

#240 — ``generate_github_issue`` constructs ``OpenAI(api_key=...)``; before it
was imported the ``NameError`` was swallowed by the broad ``except Exception``
and the helper reported "There's a problem with OpenAI" with
"name 'OpenAI' is not defined" instead of ever calling the API.
"""

import json
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase

from website.views import issue as issue_views
from website.views.issue import GithubIssueView, generate_github_issue

User = get_user_model()


class GithubIssueViewSocialTokenTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(username="u", password="x")

    def test_dispatch_without_github_token_redirects(self):
        """A signed-in user with no GitHub SocialToken is redirected to the
        social-connections page — the SocialToken lookup must resolve, not
        raise NameError."""
        request = self.factory.get("/github-issue/")
        request.user = self.user
        response = GithubIssueView.as_view()(request)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/accounts/social/connections/")


class GenerateGithubIssueOpenAITests(TestCase):
    @mock.patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    def test_uses_openai_client_when_key_is_set(self):
        """With a key configured, the helper builds an OpenAI client and
        returns the parsed issue — proving OpenAI is defined and used rather
        than failing into the error branch with a NameError."""
        fake_message = mock.Mock()
        fake_message.content = json.dumps(
            {"title": "Crash on login", "description": "It crashes", "labels": ["bug"]}
        )
        fake_response = mock.Mock(choices=[mock.Mock(message=fake_message)])
        fake_client = mock.Mock()
        fake_client.chat.completions.create.return_value = fake_response

        with mock.patch.object(issue_views, "OpenAI", return_value=fake_client) as openai_cls:
            result = generate_github_issue("login crashes")

        openai_cls.assert_called_once_with(api_key="test-key")
        self.assertNotIn("error", result)
        self.assertEqual(result["title"], "Crash on login")
        self.assertEqual(result["labels"], ["bug"])
