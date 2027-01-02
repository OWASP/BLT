import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from website.models import Domain, Hunt, HuntPrize, Issue, Organization, Winner


class BugHuntAuthorizationTests(TestCase):
    def setUp(self):
        self.admin, self.manager, self.hunter, self.other_admin = (
            User.objects.create_user(username=name, password="password")
            for name in ("org_admin", "domain_manager", "hunter", "other_admin")
        )
        self.org, self.domain, self.hunt = self._hunt("a", self.admin)
        self.other_org, self.other_domain, self.other_hunt = self._hunt("b", self.other_admin)
        self.domain.managers.add(self.manager)
        self.prize = HuntPrize.objects.create(hunt=self.hunt, name="First", value=500)
        self.other_prize = HuntPrize.objects.create(hunt=self.other_hunt, name="Other", value=900)
        self.issue = self._issue(self.hunt, self.domain)
        self.other_issue = self._issue(self.other_hunt, self.other_domain)
        self.results_url = reverse("organization_hunt_results", args=[self.hunt.pk])

    def _hunt(self, name, admin):
        org = Organization.objects.create(name=name, slug=name, url=f"https://{name}.example", admin=admin)
        domain = Domain.objects.create(name=f"{name}.example", url=f"https://{name}.example", organization=org)
        return org, domain, Hunt.objects.create(name=name, domain=domain, url=domain.url, is_published=True)

    def _issue(self, hunt, domain):
        return Issue.objects.create(user=self.hunter, hunt=hunt, domain=domain, url=domain.url, description="bug")

    def _accept(self, reward, issue=None):
        return self.client.post(reverse("accept_bug", args=[(issue or self.issue).pk, reward]))

    def _assert_not_accepted(self):
        self.issue.refresh_from_db()
        self.assertFalse(self.issue.verified)
        self.assertFalse(Winner.objects.exists())

    def test_accept_bug_needs_a_hunt_manager(self):
        self.assertIn("login", self._accept(self.prize.pk).url)
        for user in (self.hunter, self.other_admin):
            self.client.force_login(user)
            self.assertEqual(self._accept(self.prize.pk).status_code, 403)
            self.assertEqual(self._accept("no_reward").status_code, 403)
        self._assert_not_accepted()

    def test_accept_bug_rejects_get_and_foreign_prizes(self):
        self.client.force_login(self.admin)
        url = reverse("accept_bug", args=[self.issue.pk, self.prize.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self._accept(self.other_prize.pk).status_code, 404)
        self.assertEqual(self._accept("junk").status_code, 404)
        self._assert_not_accepted()

    def test_managers_can_accept_a_bug_once(self):
        for user in (self.manager, self.admin):
            self.client.force_login(user)
            self.assertEqual(self._accept(self.prize.pk).status_code, 302)
        self.issue.refresh_from_db()
        self.assertTrue(self.issue.verified)
        self.assertEqual(self.issue.rewarded, 500)
        winner = Winner.objects.get()
        self.assertEqual((winner.winner, winner.prize, winner.prize_amount), (self.hunter, self.prize, 500))

    def test_manager_page_accepts_bugs_by_post(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("show_bughunt", args=[self.hunt.pk]))
        self.assertContains(response, f'action="{reverse("accept_bug", args=[self.issue.pk, self.prize.pk])}"')
        self.assertNotContains(response, f'href="{reverse("accept_bug", args=[self.issue.pk, "no_reward"])}"')

    def test_hunt_results_are_closed_to_other_users(self):
        for user in (self.hunter, self.other_admin):
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.results_url).status_code, 403)
            data = {f"item_{self.issue.pk}": "on", f"value_{self.issue.pk}": "999", "submit": "publish"}
            self.assertEqual(self.client.post(self.results_url, data).status_code, 403)
        self._assert_not_accepted()
        self.hunt.refresh_from_db()
        self.assertFalse(self.hunt.result_published)

    def test_manager_can_publish_results_for_this_hunt_only(self):
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(self.results_url).status_code, 200)
        data = {
            "checkAll": "on",
            f"value_{self.issue.pk}": "7",
            f"item_{self.other_issue.pk}": "on",
            f"value_{self.other_issue.pk}": "50",
            "submit": "publish",
        }
        self.assertEqual(self.client.post(self.results_url, data).status_code, 200)
        self.issue.refresh_from_db()
        self.other_issue.refresh_from_db()
        self.hunt.refresh_from_db()
        self.assertEqual((self.issue.verified, self.issue.score), (True, 7))
        self.assertFalse(self.other_issue.verified)
        self.assertNotEqual(self.other_issue.score, 50)
        self.assertTrue(self.hunt.result_published)
        self.assertEqual(Winner.objects.get(hunt=self.hunt).winner, self.hunter)

        self.client.force_login(self.hunter)
        self.assertContains(self.client.get(self.results_url), self.hunter.username)

    def test_bad_score_changes_nothing(self):
        self.client.force_login(self.admin)
        data = {f"item_{self.issue.pk}": "on", f"value_{self.issue.pk}": "x", "submit": "save"}
        self.assertEqual(self.client.post(self.results_url, data).status_code, 400)
        self._assert_not_accepted()

    def _edit(self, prize, org):
        return self.client.put(
            reverse("edit_prize", args=[prize.pk, org.pk]), json.dumps({"cash_value": 1}), "application/json"
        )

    def _delete(self, prize, org):
        return self.client.delete(reverse("delete_prize", args=[prize.pk, org.pk]))

    def test_prizes_belong_to_the_organization(self):
        for call in (self._edit, self._delete):
            self.client.logout()
            self.assertEqual(call(self.prize, self.org).status_code, 302)
            self.client.force_login(self.other_admin)
            self.assertEqual(call(self.prize, self.other_org).status_code, 404)
            self.assertEqual(call(self.prize, self.org).status_code, 403)
        self.prize.refresh_from_db()
        self.assertEqual(self.prize.value, 500)

        self.client.force_login(self.admin)
        self.assertEqual(self._edit(self.prize, self.org).json(), {"success": True})
        self.prize.refresh_from_db()
        self.assertEqual(self.prize.value, 1)
        self.assertEqual(self._delete(self.prize, self.org).json(), {"success": True})
        self.assertFalse(HuntPrize.objects.filter(pk=self.prize.pk).exists())

    def test_end_bughunt_is_closed_to_other_users(self):
        url = next(
            reverse(name, args=[self.hunt.pk]) for name in ("end_bughunt",)
        )
        self.client.force_login(self.hunter)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.hunt.refresh_from_db()
        self.assertFalse(self.hunt.result_published)
