import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.db import close_old_connections, connections
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from .models import AccountState, InstanceSetup
from .services import provision_user, temporary_password, setup_code, create_first_admin, SetupClosed


class ProtectedTestView(APIView):
    def get(self, request):
        return Response({"ok": True})


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AuthTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username="admin", password="Unique-Admin-92-Secret",
        )
        AccountState.objects.create(user=self.admin, must_change_password=False)

    def post(self, client, path, data):
        return client.post("/api/auth/" + path, json.dumps(data), content_type="application/json")

    def test_temporary_password_format(self):
        passwords = [temporary_password() for _ in range(32)]
        self.assertTrue(all(len(p) == 8 and p.isalnum() for p in passwords))
        self.assertGreater(len(set(passwords)), 1)

    def test_admin_create_and_force_change(self):
        self.client.force_login(self.admin)
        response = self.post(self.client, "admin/accounts/", {"username": "GuestUser"})
        self.assertEqual(response.status_code, 201)
        info = response.json()
        temp = info["temporary_password"]
        user = get_user_model().objects.get(pk=info["id"])
        self.assertEqual(user.username, "guestuser")
        self.assertNotEqual(user.password, temp)
        self.assertTrue(user.check_password(temp))
        self.assertTrue(info["must_change_password"])
        self.assertIn("no-store", response.headers["Cache-Control"])
        member = Client()
        login_reply = self.post(member, "login/", {"username": "GuestUser", "password": temp})
        self.assertEqual(login_reply.status_code, 200)
        self.assertTrue(login_reply.json()["must_change_password"])
        request = APIRequestFactory().get("/")
        force_authenticate(request, user=user)
        self.assertEqual(ProtectedTestView.as_view()(request).status_code, 403)
        self.assertEqual(self.post(member, "change-password/", {
            "current_password": temp, "new_password": temp,
        }).status_code, 400)
        new = "New-Secret-For-Guest-27"
        changed = self.post(member, "change-password/", {"current_password": temp, "new_password": new})
        self.assertEqual(changed.status_code, 200)
        self.assertFalse(changed.json()["must_change_password"])
        self.assertEqual(member.get("/api/auth/me/").status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.check_password(temp))
        self.assertTrue(user.check_password(new))
        request = APIRequestFactory().get("/")
        force_authenticate(request, user=user)
        self.assertEqual(ProtectedTestView.as_view()(request).status_code, 200)

    def test_non_admin_cannot_create_or_reset(self):
        user, _ = provision_user("ordinary")
        self.client.force_login(user)
        self.assertEqual(self.post(self.client, "admin/accounts/", {"username": "other"}).status_code, 403)
        AccountState.objects.filter(user=user).update(must_change_password=False)
        self.assertEqual(self.post(self.client, "admin/accounts/", {"username": "other"}).status_code, 403)
        self.assertEqual(self.post(self.client, f"admin/accounts/{self.admin.pk}/reset-password/", {}).status_code, 403)

    def test_reset_revokes_old_password_and_session(self):
        user, temp = provision_user("ordinary")
        other = Client()
        self.post(other, "login/", {"username": user.username, "password": temp})
        self.client.force_login(self.admin)
        reply = self.post(self.client, f"admin/accounts/{user.pk}/reset-password/", {})
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(len(reply.json()["temporary_password"]), 8)
        self.assertEqual(other.get("/api/auth/me/").status_code, 401)
        user.refresh_from_db()
        self.assertFalse(user.check_password(temp))
        self.assertTrue(user.check_password(reply.json()["temporary_password"]))

    def test_temporary_password_can_be_changed_to_non_common_numeric_password(self):
        user, temp = provision_user("numberuser")
        self.client.force_login(user)
        reply = self.post(self.client, "change-password/", {
            "current_password": temp, "new_password": "749206",
        })
        self.assertEqual(reply.status_code, 200, reply.content)
        user.refresh_from_db()
        self.assertTrue(user.check_password("749206"))
        self.assertFalse(user.account_state.must_change_password)

    def test_duplicate_casefolded_username(self):
        provision_user("Example")
        self.client.force_login(self.admin)
        self.assertEqual(self.post(self.client, "admin/accounts/", {"username": "EXAMPLE"}).status_code, 400)

    def test_login_throttle(self):
        for _ in range(5):
            self.assertEqual(self.post(self.client, "login/", {
                "username": "admin", "password": "wrong",
            }).status_code, 401)
        self.assertEqual(self.post(self.client, "login/", {
            "username": "admin", "password": "wrong",
        }).status_code, 429)

    def test_login_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        data = {"username": "admin", "password": "Unique-Admin-92-Secret"}
        self.assertEqual(self.post(client, "login/", data).status_code, 403)
        token = client.get("/api/auth/csrf/").json()["csrf_token"]
        response = client.post("/api/auth/login/", json.dumps(data), content_type="application/json",
                               HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200)

    def test_existing_admin_prevents_bootstrap(self):
        with self.assertRaises(CommandError):
            call_command("bootstrap_admin", "other")

    def test_bootstrap_first_admin(self):
        self.admin.delete()
        with patch("accounts.management.commands.bootstrap_admin.getpass", side_effect=[
            "Unique-First-Admin-72-Secret", "Unique-First-Admin-72-Secret",
        ]):
            call_command("bootstrap_admin", "owner")
        user = get_user_model().objects.get(username="owner")
        self.assertTrue(user.is_superuser)
        self.assertFalse(user.account_state.must_change_password)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class WebSetupTests(TestCase):
    def setUp(self):
        self.data = {
            "username": "owner", "password": "Z9!q7X",
            "confirm_password": "Z9!q7X", "setup_code": setup_code(),
        }

    def post(self, client=None, **overrides):
        client = client or self.client
        return client.post("/api/auth/setup/", json.dumps({**self.data, **overrides}),
                           content_type="application/json")

    def test_setup_status_and_one_time_admin_creation(self):
        response = self.client.get("/api/auth/setup/")
        self.assertEqual(response.json(), {"setup_required": True})
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertNotIn(setup_code(), response.content.decode())
        reply = self.post()
        self.assertEqual(reply.status_code, 201)
        self.assertTrue(reply.json()["is_admin"])
        self.assertFalse(reply.json()["must_change_password"])
        user = get_user_model().objects.get(username="owner")
        self.assertTrue(user.check_password(self.data["password"]))
        self.assertTrue(user.is_staff)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)
        self.assertEqual(self.client.get("/api/auth/setup/").json(), {"setup_required": False})
        self.assertEqual(self.post(Client(), username="other").status_code, 409)
        user.delete()
        self.assertEqual(self.post(Client(), username="other").status_code, 409)

    def test_requires_valid_code_and_confirm_and_minimum_length(self):
        self.assertEqual(self.post(setup_code="bad").status_code, 403)
        self.assertEqual(self.post(confirm_password="different").status_code, 400)
        self.assertEqual(self.post(password="Q9!xZ", confirm_password="Q9!xZ").status_code, 400)
        self.assertEqual(self.post(password="123456", confirm_password="123456").status_code, 400)
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(InstanceSetup.objects.get(pk=1).completed)

    def test_setup_accepts_a_non_common_six_digit_password(self):
        reply = self.post(password="749206", confirm_password="749206")
        self.assertEqual(reply.status_code, 201, reply.content)
        self.assertTrue(get_user_model().objects.get(username="owner").check_password("749206"))

    def test_setup_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(self.post(client).status_code, 403)
        token = client.get("/api/auth/csrf/").json()["csrf_token"]
        reply = client.post("/api/auth/setup/", json.dumps(self.data),
                            content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(reply.status_code, 201)

    def test_existing_user_disables_setup(self):
        provision_user("existing")
        self.assertEqual(self.client.get("/api/auth/setup/").json(), {"setup_required": False})
        self.assertEqual(self.post().status_code, 409)


    def test_code_is_only_printed_while_setup_is_required(self):
        out = StringIO()
        call_command("show_setup_code", stdout=out)
        self.assertIn(setup_code(), out.getvalue())
        self.assertEqual(self.post().status_code, 201)
        out = StringIO()
        call_command("show_setup_code", stdout=out)
        self.assertEqual(out.getvalue(), "")


@skipUnlessDBFeature("has_select_for_update")
@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ConcurrentSetupTests(TransactionTestCase):
    def test_only_one_concurrent_claim_succeeds(self):
        InstanceSetup.objects.update_or_create(pk=1, defaults={"completed": False})
        barrier = Barrier(2)

        def claim(username):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                create_first_admin(username, "Z9!q7X")
                return "created"
            except SetupClosed:
                return "closed"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(claim, ["owner1", "owner2"]))
        self.assertCountEqual(results, ["created", "closed"])
        self.assertEqual(get_user_model().objects.filter(is_superuser=True).count(), 1)
        self.assertTrue(InstanceSetup.objects.get(pk=1).completed)
