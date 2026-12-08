import re

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from apps.core.html import clean_html
from apps.core.models import SiteSettings
from apps.news.models import NewsPost
from apps.projects.models import Category, Project

EVIL = ('<p onclick="x()">Текст <a href="javascript:alert(1)">лінк</a></p>'
        '<script>alert(1)</script><img src=x onerror=alert(1)><style>body{}</style>'
        '<iframe src="https://evil.example"></iframe><svg><script>1</script></svg>')


class CleanHtmlTests(TestCase):
    def test_dangerous_markup_removed(self):
        out = clean_html(EVIL)
        for bad in ("<script", "alert", "onclick", "onerror", "javascript:", "<img", "<iframe", "<svg", "<style"):
            self.assertNotIn(bad, out)
        self.assertIn("Текст", out)

    def test_editor_markup_kept(self):
        html = ('<h2>Заголовок</h2><h3>Під</h3><p><strong>ж</strong> <em>к</em> '
                '<a href="https://example.com" target="_blank">сайт</a> <a href="mailto:a@b.cc">m</a></p>'
                '<ul><li>1</li></ul><ol><li>2</li></ol><blockquote><p>ц</p></blockquote>'
                '<figure class="table"><table><tbody><tr><td colspan="2">т</td></tr></tbody></table></figure>')
        out = clean_html(html)
        for good in ("<h2>", "<h3>", "<strong>", "<em>", "<ul>", "<ol>", "<blockquote>", "<table>",
                     'colspan="2"', 'href="https://example.com"', 'target="_blank"', 'href="mailto:a@b.cc"'):
            self.assertIn(good, out)
        self.assertIn('rel="noopener noreferrer"', out)

    def test_bad_target_dropped(self):
        self.assertNotIn("target", clean_html('<a href="/x" target="evil">x</a>'))


class SanitizeOnSaveTests(TestCase):
    def test_rich_text_cleaned_in_both_languages(self):
        post = NewsPost.objects.create(title_uk="Н", summary_uk="s", body_uk=EVIL, body_en=EVIL, published=True)
        post.refresh_from_db()
        for value in (post.body_uk, post.body_en):
            self.assertNotIn("<script", value)
            self.assertNotIn("javascript:", value)

    def test_privacy_text_cleaned(self):
        s = SiteSettings.load()
        s.privacy_body_uk = EVIL
        s.save()
        s.refresh_from_db()
        self.assertNotIn("<script", s.privacy_body_uk)


class SanitizeOnOutputTests(TestCase):
    """Rows written past the model (raw SQL, old data) are still cleaned when rendered."""

    def test_pages_render_clean_html(self):
        cat = Category.objects.create(name_uk="К")
        project = Project.objects.create(category=cat, title_uk="П", summary_uk="s", body_uk="b", published=True)
        post = NewsPost.objects.create(title_uk="Н", summary_uk="s", body_uk="b", published=True)
        Project.objects.filter(pk=project.pk).update(body_uk=EVIL)
        NewsPost.objects.filter(pk=post.pk).update(body_uk=EVIL)
        SiteSettings.load()
        SiteSettings.objects.update(privacy_body_uk=EVIL)
        for url in (f"/uk/projects/{project.slug}/", f"/uk/news/{post.slug}/", "/uk/privacy/"):
            with self.subTest(url=url):
                body = self.client.get(url).content.decode()
                self.assertNotIn("alert(1)", body)
                self.assertNotIn("javascript:", body)
                self.assertIn("Текст", body)


@override_settings(ADMIN_LOGIN_LIMIT=3, ADMIN_LOGIN_WINDOW=900, TRUSTED_PROXY_COUNT=0)
class AdminLoginThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_superuser("boss", "boss@example.com", "correct-horse-battery")

    def login(self, username="boss", password="wrong", ip="10.0.0.1"):
        return self.client.post("/admin/login/", {"username": username, "password": password, "next": "/admin/"},
                                REMOTE_ADDR=ip)

    def test_locked_after_limit_even_with_right_password(self):
        for _ in range(3):
            self.assertEqual(self.login().status_code, 200)
        r = self.login(password="correct-horse-battery")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Забагато невдалих спроб входу")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_username_locked_from_other_ips(self):
        for i in range(3):
            self.login(ip=f"10.0.1.{i}")
        self.assertContains(self.login(password="correct-horse-battery", ip="10.0.2.1"), "Забагато невдалих")

    def test_ip_locked_for_other_usernames(self):
        for i in range(3):
            self.login(username=f"user{i}")
        self.assertContains(self.login(username="someone"), "Забагато невдалих")

    def test_success_below_limit_resets_username_counter(self):
        self.login()
        self.login()
        r = self.login(password="correct-horse-battery")
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        for i in range(2):
            self.login(ip=f"10.0.3.{i}")
        self.assertEqual(self.login(password="correct-horse-battery", ip="10.0.4.1").status_code, 302)


class EditorUploadDisabledTests(TestCase):
    def test_upload_refused_even_for_superuser(self):
        user = User.objects.create_superuser("boss", "boss@example.com", "correct-horse-battery")
        self.client.force_login(user)
        upload = SimpleUploadedFile("x.html", b"GIF89a<script>alert(1)</script>", content_type="image/gif")
        r = self.client.post("/ckeditor5/image_upload/", {"upload": upload})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(default_storage.exists("x.html"))

    def test_admin_editor_still_renders(self):
        user = User.objects.create_superuser("boss", "boss@example.com", "correct-horse-battery")
        self.client.force_login(user)
        r = self.client.get("/admin/news/newspost/add/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "/ckeditor5/image_upload/")


class SecurityHeadersTests(TestCase):
    def test_public_pages_strict_csp_and_no_inline_code(self):
        cat = Category.objects.create(name_uk="К")
        project = Project.objects.create(category=cat, title_uk="П", summary_uk="s", body_uk="<p>b</p>",
                                         published=True)
        inline_script = re.compile(r"<script(?![^>]*\bsrc=)(?![^>]*application/ld\+json)[^>]*>", re.I)
        for url in ("/uk/", "/en/", "/uk/projects/", f"/uk/projects/{project.slug}/", "/uk/news/",
                    "/uk/vacancies/", "/uk/privacy/", "/uk/no-such-page/"):
            with self.subTest(url=url):
                r = self.client.get(url)
                csp = r.headers["Content-Security-Policy"]
                self.assertIn("script-src 'self';", csp)
                self.assertNotIn("unsafe-inline", csp)
                self.assertIn("frame-ancestors 'none'", csp)
                self.assertIn("camera=()", r.headers["Permissions-Policy"])
                html = r.content.decode()
                self.assertNotRegex(html, r"\sstyle=")
                self.assertNotRegex(html, inline_script)
                self.assertNotRegex(html, r"\son[a-z]+=")

    def test_admin_policy_allows_inline_styles_only(self):
        r = self.client.get("/admin/login/")
        csp = r.headers["Content-Security-Policy"]
        self.assertIn("style-src 'self' 'unsafe-inline'", csp)
        self.assertIn("script-src 'self';", csp)


class FaviconTests(TestCase):
    def test_favicon_served_and_linked(self):
        r = self.client.get("/favicon.ico")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "image/x-icon")
        self.assertTrue(b"".join(r).startswith(b"\x00\x00\x01\x00"))  # ICO header
        self.assertContains(self.client.get("/uk/"), 'rel="icon"')


class AdminSessionTests(TestCase):
    def test_admin_session_expires_after_working_day(self):
        User.objects.create_superuser("boss", "boss@example.com", "correct-horse-battery")
        r = self.client.post("/admin/login/", {"username": "boss", "password": "correct-horse-battery",
                                               "next": "/admin/"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.cookies["sessionid"]["max-age"], 8 * 3600)
        self.assertTrue(r.cookies["sessionid"]["httponly"])


class RateLimitStorageTests(TestCase):
    def test_counters_survive_a_flood_of_other_keys(self):
        from apps.core import ratelimit as rl

        cache.clear()
        names = [f"user{i}" for i in range(400)]  # more than Django's default MAX_ENTRIES (300)
        for name in names:
            rl.hit("login-user", name, 900)
        # Nothing was culled: with the default limit about a third of the counters would be gone.
        self.assertEqual(sum(rl.count("login-user", name) for name in names), 400)


class IpBucketTests(TestCase):
    def test_buckets(self):
        from apps.core.ratelimit import ip_bucket

        self.assertEqual(ip_bucket("203.0.113.7"), "203.0.113.7")
        self.assertEqual(ip_bucket("2001:db8:1:2:aaaa::1"), "2001:db8:1:2::/64")
        self.assertEqual(ip_bucket("2001:db8:1:2:ffff:1:2:3"), "2001:db8:1:2::/64")
        self.assertNotEqual(ip_bucket("2001:db8:1:3::1"), "2001:db8:1:2::/64")
        self.assertEqual(ip_bucket("::ffff:203.0.113.7"), "203.0.113.7")
        self.assertEqual(ip_bucket(""), "")

    @override_settings(ADMIN_LOGIN_LIMIT=3, TRUSTED_PROXY_COUNT=0)
    def test_admin_login_ipv6_rotation_within_64_is_limited(self):
        cache.clear()
        for i in range(3):
            self.client.post("/admin/login/", {"username": f"u{i}", "password": "x"},
                             REMOTE_ADDR=f"2001:db8:1:2::{i + 1}")
        r = self.client.post("/admin/login/", {"username": "other", "password": "x"},
                             REMOTE_ADDR="2001:db8:1:2:ffff::9")
        self.assertContains(r, "Забагато невдалих")

    @override_settings(CONTACT_RATE_LIMIT=5, CONTACT_INVALID_LIMIT=2, TRUSTED_PROXY_COUNT=0)
    def test_contact_ipv6_rotation_within_64_is_limited(self):
        cache.clear()
        for i in range(2):
            self.client.post("/uk/contact/", {"name": "x"}, REMOTE_ADDR=f"2001:db8:9:9::{i + 1}")
        r = self.client.post("/uk/contact/", {"name": "x"}, REMOTE_ADDR="2001:db8:9:9::77")
        self.assertEqual(r.status_code, 429)


class MediaHeadersTests(TestCase):
    def headers_for(self, path):
        from django.http import HttpResponse
        from django.test import RequestFactory

        from apps.core.middleware import SecurityHeadersMiddleware

        return SecurityHeadersMiddleware(lambda request: HttpResponse("x"))(RequestFactory().get(path)).headers

    def test_media_files_sandboxed(self):
        csp = self.headers_for("/media/partners/logo.svg")["Content-Security-Policy"]
        self.assertEqual(csp, "default-src 'none'; style-src 'unsafe-inline'; sandbox")

    def test_other_paths_keep_their_policies(self):
        self.assertIn("script-src 'self';", self.headers_for("/uk/")["Content-Security-Policy"])
        self.assertIn("'unsafe-inline'", self.headers_for("/admin/")["Content-Security-Policy"])
        self.assertNotIn("sandbox", self.headers_for("/uk/media/")["Content-Security-Policy"])
