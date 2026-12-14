from datetime import timedelta

from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from box.models import Profile, Question, RateLimit


class PublicBoxTests(TestCase):
    @override_settings(BLOG_URL="https://blog.example.org/")
    def test_blog_link_is_optional_and_default_avatar_is_local(self):
        response = self.client.get("/")
        self.assertContains(response, 'href="https://blog.example.org/"')
        self.assertContains(response, 'src="/static/art/avatar.jpg"')
        self.assertIn("img-src 'self';", response.headers["Content-Security-Policy"])
        with self.settings(BLOG_URL=""):
            self.assertNotContains(self.client.get("/"), ">博客</a>")

    def test_new_question_has_its_own_page(self):
        home = self.client.get("/")
        self.assertContains(home, 'href="/new"')
        self.assertNotContains(home, "data-editor")
        self.assertEqual(self.client.post("/", {"body": "test"}).status_code, 405)
        self.assertFalse(Question.objects.exists())
        editor = self.client.get("/new")
        self.assertContains(editor, "data-editor")
        self.assertContains(editor, 'href="/">← 返回')
        self.assertNotContains(editor, 'id="feed"')

    def test_submission_confirms_without_exposing_the_pending_question(self):
        response = self.client.post("/new", {"body": "  怎么求导？  ", "answer": "forged"})
        question = Question.objects.get()
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertEqual(question.body, "怎么求导？")
        self.assertFalse(question.answer)
        self.assertIsNone(question.answered_at)
        home = self.client.get("/")
        self.assertContains(home, "已匿名发送，箱主回答后才会公开。")
        self.assertNotContains(home, question.body)
        self.assertNotContains(home, str(question.pk))
        for visitor in (self.client, Client()):
            self.assertEqual(visitor.get(question.get_absolute_url()).status_code, 404)
            self.assertEqual(visitor.head(question.get_absolute_url()).status_code, 404)
            self.assertNotContains(visitor.get("/?q=求导"), question.body)

    def test_hidden_questions_are_excluded_from_lists_search_and_permalinks(self):
        hidden = Question.objects.create(body="hidden text", hidden=True)
        published = Question.objects.create(body="hidden answer", hidden=True)
        published.publish("secret reply")
        for path in ["/", "/?q=hidden", "/?q=secret"]:
            response = self.client.get(path)
            self.assertEqual(response.context["page"].paginator.count, 0)
            self.assertNotContains(response, 'class="tabs"')
        for item in (hidden, published):
            self.assertEqual(self.client.get(item.get_absolute_url()).status_code, 404)

    def test_home_only_searches_and_lists_published_answers_in_publication_order(self):
        first = Question.objects.create(body="older")
        second = Question.objects.create(body="newer")
        Question.objects.create(body="Euler question")
        second.publish("A")
        first.publish("Euler")
        home = self.client.get("/")
        self.assertEqual(list(home.context["page"]), [first, second])
        self.assertNotContains(home, 'class="tabs"')
        self.assertNotContains(home, 'name="tab"')
        self.assertEqual(list(self.client.get("/?q=euler").context["page"]), [first])
        self.assertEqual(list(self.client.get("/?q=newer").context["page"]), [second])
        self.assertContains(self.client.get(first.get_absolute_url()), 'href="/new"')

    def test_pagination_and_editor_links_only_preserve_search_and_page(self):
        Question.objects.bulk_create(
            [
                Question(body=f"ask {i}", answer="ok", answered_at=timezone.now())
                for i in range(12)
            ]
        )
        Question.objects.create(body="ask privately")
        response = self.client.get("/?q=ask&page=2&extra=ignored")
        self.assertEqual(len(response.context["page"]), 2)
        self.assertContains(response, 'href="?q=ask&amp;page=1"')
        self.assertContains(response, 'href="/new?q=ask&amp;page=2"')
        editor = self.client.get("/new?q=ask&page=2&extra=ignored")
        self.assertContains(editor, 'href="/?q=ask&amp;page=2">← 返回')

    def test_disabled_box_does_not_accept_direct_posts(self):
        profile = Profile.load()
        profile.is_open = False
        profile.save()
        item = Question.objects.create(body="已有问题")
        item.publish("已有回答")
        self.assertContains(self.client.get("/"), item.body)
        for path in ["/", item.get_absolute_url(), "/new"]:
            response = self.client.get(path)
            self.assertNotContains(response, 'href="/new"')
            self.assertNotContains(response, "data-editor")
        self.assertContains(self.client.post("/new", {"body": "test"}), "提问箱暂时关闭")
        self.assertEqual(Question.objects.count(), 1)

    def test_submission_limits_and_duplicate_handling(self):
        for body in ["  ", "a" * 5001]:
            self.assertEqual(self.client.post("/new", {"body": body}).status_code, 200)
        self.assertFalse(Question.objects.exists())
        for visitor in (self.client, Client()):
            response = visitor.post("/new", {"body": "hello "}, follow=True)
            self.assertRedirects(response, "/")
            self.assertContains(response, "已匿名发送，箱主回答后才会公开。")
        self.assertEqual(Question.objects.count(), 1)

    def test_markdown_escaped_before_browser_render(self):
        item = Question.objects.create(body="<script>alert(1)</script>")
        item.publish("ok")
        response = self.client.get(item.get_absolute_url())
        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, item.body)
        self.assertIn("script-src 'self'", response.headers["Content-Security-Policy"])

    def test_question_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/new", {"body": "spam"}).status_code, 403)

    def test_owner_routes_require_authentication_and_registration_does_not_exist(self):
        item = Question.objects.create(body="one")
        for url in ["/register/", "/signup/", "/admin/", "/accounts/signup/"]:
            self.assertEqual(self.client.get(url).status_code, 404)
        for url in [
            "/inbox/",
            "/inbox/answered/",
            "/inbox/hidden/",
            "/settings/",
            reverse("answer", args=[item.pk]),
        ]:
            self.assertRedirects(self.client.get(url), f"/login/?next={url}")
        for action in ["delete", "hide", "restore", "answer"]:
            url = f"/inbox/{item.pk}/{action}/"
            response = self.client.post(url, {"answer": "my answer"})
            self.assertEqual(response.status_code, 302)
            self.assertIn("/login/", response.url)
        item.refresh_from_db()
        self.assertFalse(item.answer)
        self.assertFalse(item.hidden)

    @override_settings(ASK_LIMIT=1)
    def test_rate_limiting_expires_and_does_not_persist_raw_address(self):
        address = "192.0.2.20"
        self.client.post("/new", {"body": "first"}, REMOTE_ADDR=address)
        blocked = self.client.post("/new", {"body": "next"}, REMOTE_ADDR=address)
        self.assertContains(blocked, "提问太频繁", status_code=429)
        self.assertNotIn(address, RateLimit.objects.get().key)
        self.assertFalse(
            any(address in str(value) for value in Question.objects.get().__dict__.values())
        )
        other = self.client.post("/new", {"body": "other"}, REMOTE_ADDR="192.0.2.21")
        self.assertEqual(other.status_code, 302)
        RateLimit.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(
            self.client.post("/new", {"body": "next"}, REMOTE_ADDR=address).status_code, 302
        )
        self.assertEqual(RateLimit.objects.count(), 1)
