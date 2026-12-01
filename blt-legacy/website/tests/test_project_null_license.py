import unittest.mock as mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from website.models import Project, Repo

User = get_user_model()


def _mock_response(status_code, payload):
    resp = mock.MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    return resp


class ProjectNullLicenseTestCase(TestCase):
    """Regression tests for handling `"license": null` from GitHub API (#246)."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123",
        )
        self.client.force_login(self.user)

    def _post_technical_update(self, repo, repo_payload):
        def fake_get(url, headers=None, **kwargs):
            if url == "https://api.github.com/repos/example/no-license-repo":
                return _mock_response(200, repo_payload)
            return _mock_response(404, {})

        with mock.patch("website.views.project.requests.get", side_effect=fake_get):
            return self.client.post(
                reverse("repo_detail", kwargs={"slug": repo.slug}),
                {"section": "technical"},
            )

    @override_settings(GITHUB_TOKEN="fake-token")
    def test_repo_detail_technical_update_handles_null_license(self):
        project = Project.objects.create(name="Test Project", description="Desc")
        repo = Repo.objects.create(
            project=project,
            slug="no-license-repo",
            name="no-license-repo",
            repo_url="https://github.com/example/no-license-repo",
            license="MIT",
        )

        response = self._post_technical_update(repo, {"language": "Python", "size": 42, "license": None})

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["data"]["license"], "Not specified")
        repo.refresh_from_db()
        self.assertIsNone(repo.license)

    @override_settings(GITHUB_TOKEN="fake-token")
    def test_repo_detail_technical_update_sets_valid_license(self):
        project = Project.objects.create(name="Test Project", description="Desc")
        repo = Repo.objects.create(
            project=project,
            slug="no-license-repo",
            name="no-license-repo",
            repo_url="https://github.com/example/no-license-repo",
            license=None,
        )

        response = self._post_technical_update(
            repo, {"language": "Python", "size": 42, "license": {"name": "MIT License"}}
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["data"]["license"], "MIT License")
        repo.refresh_from_db()
        self.assertEqual(repo.license, "MIT License")

    @override_settings(GITHUB_TOKEN="fake-token")
    def test_repo_detail_technical_update_handles_missing_license_key(self):
        project = Project.objects.create(name="Test Project", description="Desc")
        repo = Repo.objects.create(
            project=project,
            slug="no-license-repo",
            name="no-license-repo",
            repo_url="https://github.com/example/no-license-repo",
            license="MIT",
        )

        response = self._post_technical_update(repo, {"language": "Python", "size": 42})

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["data"]["license"], "Not specified")
        repo.refresh_from_db()
        self.assertIsNone(repo.license)

    @override_settings(GITHUB_TOKEN="fake-token")
    def test_create_project_handles_null_license(self):
        def fake_get(url, headers=None, **kwargs):
            if url == "https://api.github.com/repos/example/no-license-repo":
                return _mock_response(
                    200,
                    {
                        "name": "no-license-repo",
                        "full_name": "example/no-license-repo",
                        "description": "A repo without a license",
                        "homepage": "",
                        "stargazers_count": 1,
                        "forks_count": 0,
                        "updated_at": "2026-01-01T00:00:00Z",
                        "pushed_at": "2026-01-01T00:00:00Z",
                        "watchers_count": 1,
                        "language": "Python",
                        "license": None,
                        "network_count": 0,
                        "subscribers_count": 0,
                        "size": 10,
                        "owner": {"avatar_url": "https://example.com/avatar.png"},
                    },
                )
            if "/contributors" in url:
                return _mock_response(200, [])
            if "/search/issues" in url:
                return _mock_response(200, {"total_count": 0})
            if url.endswith("/releases/latest"):
                return _mock_response(404, {})
            return _mock_response(404, {})

        with (
            mock.patch(
                "website.views.project.socket.getaddrinfo",
                return_value=[(2, 1, 6, "", ("93.184.216.34", 0))],
            ),
            mock.patch("website.views.project.requests.get", side_effect=fake_get),
        ):
            response = self.client.post(
                reverse("create_project"),
                {
                    "name": "Null License Project",
                    "description": "Desc",
                    "repo_urls[]": ["https://github.com/example/no-license-repo"],
                    "repo_types[]": ["main"],
                },
            )

        self.assertEqual(response.status_code, 201)
        repo = Repo.objects.get(repo_url="https://github.com/example/no-license-repo")
        self.assertIsNone(repo.license)
