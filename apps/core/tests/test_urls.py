from django.test import TestCase


class HomeAndI18nTests(TestCase):
    def test_root_redirects_to_language_prefix(self):
        response = self.client.get("/", HTTP_ACCEPT_LANGUAGE="uk")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/uk/")

    def test_home_ok_in_both_languages(self):
        for lang in ("uk", "en"):
            with self.subTest(lang=lang):
                response = self.client.get(f"/{lang}/")
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, f'<html lang="{lang}">')

    def test_unknown_page_is_404(self):
        self.assertEqual(self.client.get("/uk/no-such-page/").status_code, 404)


class HealthzTests(TestCase):
    def test_healthz_ok(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
        self.assertIn("no-cache", response["Cache-Control"])

    def test_healthz_not_language_prefixed(self):
        self.assertEqual(self.client.get("/uk/healthz/").status_code, 404)

    def test_admin_not_language_prefixed(self):
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith("/admin/login/"))
