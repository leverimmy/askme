from io import BytesIO
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from box.models import Profile, Question

User = get_user_model()


class LoginTests(TestCase):
    @patch("sys.stdin.isatty", return_value=True)
    @patch("getpass.getpass")
    def test_owner_command_creates_then_resets_one_account(self, password, isatty):
        password.return_value = "initial-test-passphrase-47"
        call_command("owner")
        owner = User.objects.get()
        self.assertEqual(owner.username, settings.OWNER_USERNAME)
        self.assertTrue(owner.is_superuser)
        self.assertTrue(owner.check_password(password.return_value))
        password.return_value = "new-test-passphrase-89"
        call_command("owner")
        self.assertTrue(User.objects.get().check_password(password.return_value))

    def test_only_configured_active_superuser_can_login(self):
        owner = User.objects.create_superuser(username=settings.OWNER_USERNAME, password="test")
        User.objects.create_superuser(username="other", password="test")
        self.assertFalse(self.client.login(username="other", password="test"))
        self.assertTrue(self.client.login(username=owner.username, password="test"))
        self.assertEqual(self.client.get("/inbox/").status_code, 200)
        owner.is_superuser = False
        owner.save()
        self.assertEqual(self.client.get("/inbox/").status_code, 302)
        self.assertFalse(self.client.login(username=owner.username, password="test"))

    @override_settings(LOGIN_LIMIT=1)
    def test_login_rate_limit_is_independent_of_asking(self):
        credentials = {"username": "unknown", "password": "wrong"}
        self.assertContains(self.client.post("/login/", credentials), "用户名或密码不正确")
        self.assertEqual(self.client.post("/login/", credentials).status_code, 429)
        self.assertEqual(self.client.post("/new", {"body": "hi"}).status_code, 302)


class OwnerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(username=settings.OWNER_USERNAME)
        cls.item = Question.objects.create(body="test question")

    def setUp(self):
        self.client.force_login(self.owner)
        self.visitor = Client()

    def moderate(self, action):
        return self.client.post(reverse("moderate", args=[self.item.pk, action]))

    def test_inbox_still_starts_with_pending_questions(self):
        inbox = self.client.get("/inbox/")
        self.assertEqual(inbox.context["current"], "pending")
        self.assertContains(inbox, self.item.body)
        self.assertNotContains(inbox, 'href="/new"')

    def test_answer_and_edit_keep_permalink_and_publication_time(self):
        url = reverse("answer", args=[self.item.pk])
        self.assertContains(self.client.get(url), self.item.body)
        self.assertContains(self.client.post(url, {"answer": " "}), "必填")
        self.item.refresh_from_db()
        self.assertIsNone(self.item.answered_at)
        self.assertRedirects(
            self.client.post(url, {"answer": "**yes**"}), self.item.get_absolute_url()
        )
        self.item.refresh_from_db()
        published = self.item.answered_at
        self.assertIsNotNone(published)
        self.assertContains(self.visitor.get("/"), "**yes**")
        self.assertNotContains(self.visitor.get("/?tab=pending"), self.item.body)
        self.assertContains(self.client.get(url), "**yes**")
        self.client.post(url, {"answer": "edited"})
        self.item.refresh_from_db()
        self.assertEqual(self.item.answered_at, published)
        self.assertContains(self.visitor.get(self.item.get_absolute_url()), "edited")

    def test_hide_restore_and_delete(self):
        self.item.publish("reply")
        self.moderate("hide")
        self.assertContains(self.client.get("/inbox/?tab=hidden"), self.item.body)
        self.assertEqual(self.visitor.get(self.item.get_absolute_url()).status_code, 404)
        self.assertEqual(
            self.client.get(reverse("answer", args=[self.item.pk])).status_code, 404
        )
        self.moderate("restore")
        self.assertContains(self.visitor.get(self.item.get_absolute_url()), "reply")
        self.moderate("delete")
        self.assertFalse(Question.objects.exists())

    def test_moderation_requires_post_and_known_action(self):
        self.assertEqual(
            self.client.get(reverse("moderate", args=[self.item.pk, "delete"])).status_code, 405
        )
        self.assertEqual(self.moderate("unknown").status_code, 404)
        self.assertTrue(Question.objects.exists())

    def test_settings_initially_show_saved_values_without_validation(self):
        profile = Profile.load()
        response = self.client.get("/settings/")
        self.assertFalse(response.context["form"].is_bound)
        self.assertContains(response, profile.bio)
        self.assertContains(response, profile.prompt)
        self.assertNotContains(response, "必填")

    def test_profile_settings_avatar_and_closure(self):
        data = {"name": "Me", "bio": "Welcome", "prompt": "Ask!"}
        image = BytesIO()
        Image.new("RGB", (220, 130)).save(image, "PNG")
        photo = SimpleUploadedFile("photo.png", image.getvalue(), content_type="image/png")
        self.assertRedirects(self.client.post("/settings/", {**data, "photo": photo}), "/")
        home = self.visitor.get("/")
        self.assertContains(home, "Welcome")
        self.assertContains(home, 'src="/avatar.webp"')
        self.assertFalse(Profile.load().is_open)
        avatar = self.visitor.get("/avatar.webp")
        self.assertEqual(avatar.headers["Content-Type"], "image/webp")
        self.assertEqual(Image.open(BytesIO(avatar.content)).size, (192, 192))
        self.client.post("/settings/", {**data, "remove_photo": "on", "is_open": "on"})
        self.assertContains(self.visitor.get("/new"), "Ask!")
        self.assertContains(self.visitor.get("/"), 'src="/static/art/avatar.jpg"')
        self.assertEqual(self.visitor.get("/avatar.webp").status_code, 404)

    def test_invalid_image_rejected(self):
        photo = SimpleUploadedFile("photo.jpg", b"not an image")
        response = self.client.post("/settings/", {"photo": photo})
        self.assertContains(response, "请选择有效的")
        self.assertFalse(Profile.load().avatar)
