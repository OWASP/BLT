import os
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from website.models import Queue

MUTATING_ROUTES = ("queue_create", "queue_launch_page")
ITEM_ROUTES = ("queue_edit", "queue_delete", "queue_launch")


class QueueAuthorizationTests(TestCase):
    """
    Only the configured Q_ID user or a superuser may view or mutate the
    social-media queue. Everyone else is redirected to the homepage and the
    queue is left untouched.
    """

    def setUp(self):
        self.url = reverse("queue_list")
        self.home_url = reverse("home")

        self.q_user = User.objects.create_user(username="queue_owner", password="password")
        self.superuser = User.objects.create_superuser(
            username="queue_admin", email="admin@example.com", password="password"
        )
        self.ordinary_user = User.objects.create_user(username="ordinary", password="password")

        self.pending_item = Queue.objects.create(message="Official BLT announcement")
        self.launched_at = timezone.now() - timedelta(days=1)
        self.launched_item = Queue.objects.create(
            message="Already launched post", launched=True, launched_at=self.launched_at
        )

        # Make the Q_ID user the configured queue owner for every test.
        env_patcher = patch.dict(os.environ, {"Q_ID": str(self.q_user.id)})
        env_patcher.start()
        self.addCleanup(env_patcher.stop)

    def _snapshot(self):
        return list(Queue.objects.order_by("id").values_list("id", "message", "launched", "launched_at"))

    def _assert_denied(self, response):
        # Following the redirect target would raise NoReverseMatch if the deny
        # path still referenced a non-existent URL name.
        self.assertRedirects(response, self.home_url, fetch_redirect_response=False)

    # ----- ordinary authenticated users are denied -----

    def test_ordinary_user_cannot_view_queue(self):
        self.client.force_login(self.ordinary_user)
        self._assert_denied(self.client.get(self.url))

    def test_ordinary_user_cannot_create_queue_item(self):
        self.client.force_login(self.ordinary_user)
        before = self._snapshot()

        response = self.client.post(self.url, {"action": "create", "message": "Visit evil.example"})

        self._assert_denied(response)
        self.assertEqual(self._snapshot(), before)
        self.assertFalse(Queue.objects.filter(message="Visit evil.example").exists())

    def test_ordinary_user_cannot_edit_queue_item(self):
        self.client.force_login(self.ordinary_user)
        before = self._snapshot()

        response = self.client.post(
            self.url,
            {"action": "edit", "queue_id": self.pending_item.id, "message": "Visit evil.example"},
        )

        self._assert_denied(response)
        self.assertEqual(self._snapshot(), before)
        self.pending_item.refresh_from_db()
        self.assertEqual(self.pending_item.message, "Official BLT announcement")

    def test_ordinary_user_cannot_delete_queue_item(self):
        self.client.force_login(self.ordinary_user)
        before = self._snapshot()

        response = self.client.post(self.url, {"action": "delete", "queue_id": self.pending_item.id})

        self._assert_denied(response)
        self.assertEqual(self._snapshot(), before)
        self.assertTrue(Queue.objects.filter(id=self.pending_item.id).exists())

    def test_ordinary_user_cannot_launch_pending_queue_item(self):
        self.client.force_login(self.ordinary_user)
        before = self._snapshot()

        response = self.client.post(self.url, {"action": "launch", "queue_id": self.pending_item.id})

        self._assert_denied(response)
        self.assertEqual(self._snapshot(), before)
        self.pending_item.refresh_from_db()
        self.assertFalse(self.pending_item.launched)
        self.assertIsNone(self.pending_item.launched_at)

    def test_ordinary_user_cannot_relaunch_launched_queue_item(self):
        self.client.force_login(self.ordinary_user)
        before = self._snapshot()

        response = self.client.post(self.url, {"action": "launch", "queue_id": self.launched_item.id})

        self._assert_denied(response)
        self.assertEqual(self._snapshot(), before)

    def test_ordinary_user_denied_when_q_id_not_configured(self):
        self.client.force_login(self.ordinary_user)
        before = self._snapshot()

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("Q_ID", None)
            get_response = self.client.get(self.url)
            post_response = self.client.post(self.url, {"action": "delete", "queue_id": self.pending_item.id})

        self._assert_denied(get_response)
        self._assert_denied(post_response)
        self.assertEqual(self._snapshot(), before)

    # ----- anonymous users are denied -----

    def test_anonymous_get_redirects_home(self):
        self._assert_denied(self.client.get(self.url))

    def test_anonymous_post_redirects_home_without_changes(self):
        before = self._snapshot()

        response = self.client.post(self.url, {"action": "delete", "queue_id": self.pending_item.id})

        self._assert_denied(response)
        self.assertEqual(self._snapshot(), before)

    # ----- authorized users keep full access -----

    def _assert_authorized_operations(self, user):
        self.client.force_login(user)

        # View
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "queue/list.html")
        self.assertTrue(response.context["is_launch_authorized"])

        # Create
        response = self.client.post(self.url, {"action": "create", "message": "New official post"})
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.assertTrue(Queue.objects.filter(message="New official post").exists())

        # Edit
        response = self.client.post(
            self.url,
            {"action": "edit", "queue_id": self.pending_item.id, "message": "Edited official post"},
        )
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.pending_item.refresh_from_db()
        self.assertEqual(self.pending_item.message, "Edited official post")

        # First launch marks the item launched and sends the user to the X intent.
        response = self.client.post(self.url, {"action": "launch", "queue_id": self.pending_item.id})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "https://x.com/intent/tweet?text=Edited+official+post")
        self.pending_item.refresh_from_db()
        self.assertTrue(self.pending_item.launched)

        # Re-launch of an already launched item updates the timestamp.
        response = self.client.post(self.url, {"action": "launch", "queue_id": self.launched_item.id})
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.launched_item.refresh_from_db()
        self.assertTrue(self.launched_item.launched)
        self.assertGreater(self.launched_item.launched_at, self.launched_at)

        # Delete
        response = self.client.post(self.url, {"action": "delete", "queue_id": self.pending_item.id})
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.assertFalse(Queue.objects.filter(id=self.pending_item.id).exists())

    def test_q_id_user_retains_queue_access(self):
        self._assert_authorized_operations(self.q_user)

    def test_superuser_retains_queue_access(self):
        self._assert_authorized_operations(self.superuser)

    def test_superuser_retains_queue_access_without_q_id(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("Q_ID", None)
            self._assert_authorized_operations(self.superuser)

    # ----- every queue route shares the same check -----

    def test_ordinary_user_denied_on_every_queue_route(self):
        self.client.force_login(self.ordinary_user)
        before = self._snapshot()

        urls = [reverse(name) for name in MUTATING_ROUTES]
        urls += [reverse(name, args=[self.pending_item.id]) for name in ITEM_ROUTES]
        for url in urls:
            for action in ("create", "edit", "delete", "launch"):
                with self.subTest(url=url, action=action):
                    response = self.client.post(
                        url, {"action": action, "queue_id": self.pending_item.id, "message": "Visit evil.example"}
                    )
                    self._assert_denied(response)

        self.assertEqual(self._snapshot(), before)

    def test_ordinary_user_cannot_update_txid(self):
        self.client.force_login(self.ordinary_user)
        url = reverse("queue_update_txid", args=[self.launched_item.id])

        response = self.client.post(url, {"txid": "evil", "url": "https://evil.example"})

        self.assertEqual(response.status_code, 401)
        self.launched_item.refresh_from_db()
        self.assertIsNone(self.launched_item.txid)
        self.assertIsNone(self.launched_item.url)

    def test_anonymous_cannot_update_txid(self):
        url = reverse("queue_update_txid", args=[self.launched_item.id])

        response = self.client.post(url, {"txid": "evil"})

        self.assertEqual(response.status_code, 401)

    def test_q_id_user_can_update_txid(self):
        self.client.force_login(self.q_user)
        url = reverse("queue_update_txid", args=[self.launched_item.id])

        response = self.client.post(url, {"txid": "123", "url": "https://x.com/owasp_blt/status/123"})

        self.assertEqual(response.status_code, 200)
        self.launched_item.refresh_from_db()
        self.assertEqual(self.launched_item.txid, "123")
        self.assertEqual(self.launched_item.url, "https://x.com/owasp_blt/status/123")


class SocialFeedTests(TestCase):
    def test_invalid_page_falls_back_to_first_page(self):
        Queue.objects.create(message="Launched post", launched=True, launched_at=timezone.now())

        response = self.client.get(reverse("social"), {"page": "not-a-number"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 1)
