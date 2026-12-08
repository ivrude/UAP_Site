from django.contrib.auth.models import User
from django.test import TestCase

from apps.contact.models import Message
from apps.core.models import SiteSettings


class AdminSmokeTests(TestCase):
    """Every admin list/add page opens for a superuser."""

    def setUp(self):
        self.user = User.objects.create_superuser("admin", "admin@example.com", "pass-12345")
        self.client.force_login(self.user)

    def test_changelists_and_add_pages(self):
        for model in ("projects/category", "projects/project", "partners/partner", "partners/certificate",
                      "team/teammember", "news/newspost", "vacancies/vacancy"):
            for suffix in ("", "add/"):
                with self.subTest(model=model, page=suffix or "list"):
                    self.assertEqual(self.client.get(f"/admin/{model}/{suffix}").status_code, 200)

    def test_site_settings_list_redirects_to_single_object(self):
        response = self.client.get("/admin/core/sitesettings/")
        self.assertRedirects(response, "/admin/core/sitesettings/1/change/")
        self.assertEqual(self.client.get("/admin/core/sitesettings/1/change/").status_code, 200)
        self.assertEqual(SiteSettings.objects.count(), 1)

    def test_messages_read_only(self):
        msg = Message.objects.create(name="Іван", email="i@example.com", type="tender", text="Привіт", consent=True)
        self.assertEqual(self.client.get("/admin/contact/message/").status_code, 200)
        self.assertEqual(self.client.get("/admin/contact/message/add/").status_code, 403)
        page = self.client.get(f"/admin/contact/message/{msg.pk}/change/")
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'name="text"')
        self.assertContains(page, 'name="processed"')

    def test_context_processor(self):
        settings = SiteSettings.load()
        settings.phone_primary = "+380 44 000 00 00"
        settings.save()
        response = self.client.get("/uk/")
        self.assertEqual(response.context["site_settings"].phone_primary, "+380 44 000 00 00")
