import datetime

from django.test import TestCase
from django.utils import translation

from apps.contact.models import Message
from apps.core.models import Fact, SiteSettings
from apps.news.models import NewsPost
from apps.partners.models import Certificate, Partner
from apps.projects.models import Category, Project
from apps.vacancies.models import Vacancy


class PublicPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.heat = Category.objects.create(name_uk="Теплоенергетика", name_en="Heat energy")
        cls.rad = Category.objects.create(name_uk="Радіаційний контроль", name_en="Radiation control")
        common = dict(summary_uk="Анонс", body_uk="<p>Текст</p>", published=True)
        cls.p1 = Project.objects.create(category=cls.heat, title_uk="Котельня", title_en="Boiler house", on_home=True, **common)
        cls.p2 = Project.objects.create(category=cls.rad, title_uk="Пульт-Зета", **common)
        cls.draft = Project.objects.create(category=cls.rad, title_uk="Чернетка", summary_uk="s", body_uk="b")
        cls.post = NewsPost.objects.create(title_uk="Новина", summary_uk="s", body_uk="<p>b</p>", published=True)
        cls.hidden_post = NewsPost.objects.create(title_uk="Прихована", summary_uk="s", body_uk="b")
        cls.vacancy = Vacancy.objects.create(title_uk="Інженер", summary_uk="s", body_uk="b", active=True)
        cls.closed = Vacancy.objects.create(title_uk="Закрита", summary_uk="s", body_uk="b")
        s = SiteSettings.load()
        s.phone_primary, s.address_uk, s.address_en = "+38 044 000 00 00", "м. Київ", "Kyiv"
        s.save()
        Fact.objects.create(settings=s, value="2003", label_uk="рік заснування", label_en="year founded")
        Partner.objects.create(name="Partner A")

    def test_all_pages_ok_in_both_languages(self):
        urls = ["/{l}/", "/{l}/projects/", f"/{{l}}/projects/{self.p1.slug}/", "/{l}/news/",
                f"/{{l}}/news/{self.post.slug}/", "/{l}/vacancies/", f"/{{l}}/vacancies/{self.vacancy.slug}/",
                "/{l}/privacy/"]
        for lang in ("uk", "en"):
            for url in urls:
                with self.subTest(url=url.format(l=lang)):
                    r = self.client.get(url.format(l=lang))
                    self.assertEqual(r.status_code, 200)
                    self.assertContains(r, f'<html lang="{lang}">')
                    self.assertEqual(r.content.decode().count("<h1"), 1)

    def test_unpublished_and_inactive_are_404(self):
        for url in (f"/uk/projects/{self.draft.slug}/", f"/uk/news/{self.hidden_post.slug}/",
                    f"/uk/vacancies/{self.closed.slug}/", "/uk/projects/no-such/"):
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 404)
                self.assertContains(r, "404", status_code=404)

    def test_lists_hide_drafts(self):
        self.assertNotContains(self.client.get("/uk/projects/"), "Чернетка")
        self.assertNotContains(self.client.get("/uk/news/"), "Прихована")
        self.assertNotContains(self.client.get("/uk/vacancies/"), "Закрита")

    def test_home_content_and_translations(self):
        r = self.client.get("/en/")
        self.assertContains(r, "Boiler house")
        self.assertContains(r, "year founded")
        self.assertContains(r, "Kyiv")
        self.assertContains(r, "Partner A")
        self.assertContains(r, "Contact us")  # template string translated via .po
        r = self.client.get("/uk/")
        self.assertContains(r, "Котельня")
        self.assertContains(r, "Зв’язатися з нами")
        self.assertNotContains(r, "Пульт-Зета")  # not on_home

    def test_english_falls_back_to_ukrainian_title(self):
        self.assertContains(self.client.get(f"/en/projects/{self.p2.slug}/"), "Пульт-Зета")

    def test_category_filter(self):
        r = self.client.get(f"/uk/projects/?category={self.heat.slug}")
        self.assertContains(r, "Котельня")
        self.assertNotContains(r, "Пульт-Зета")
        self.assertContains(r, 'aria-current="true">Теплоенергетика')
        self.assertEqual(self.client.get("/uk/projects/?category=unknown").status_code, 404)

    def test_news_pagination(self):
        for i in range(10):
            NewsPost.objects.create(title_uk=f"Н{i}", summary_uk="s", body_uk="b", published=True,
                                    date=datetime.date(2026, 1, 1) + datetime.timedelta(days=i))
        r = self.client.get("/uk/news/")
        self.assertEqual(len(r.context["posts"]), 9)
        self.assertContains(r, 'aria-current="page">1</a>')
        self.assertEqual(self.client.get("/uk/news/?page=2").status_code, 200)
        self.assertEqual(self.client.get("/uk/news/?page=99").status_code, 404)

    def test_language_switch_links(self):
        r = self.client.get(f"/uk/projects/?category={self.heat.slug}")
        self.assertContains(r, f'href="/en/projects/?category={self.heat.slug}" hreflang="en"')
        self.assertContains(r, 'href="/uk/projects/?category=')

    def test_nav_marks_current_section(self):
        self.assertContains(self.client.get("/uk/news/"), 'href="/uk/news/" aria-current="page"')

    def test_vacancy_apply_prefills_form(self):
        r = self.client.get(f"/uk/vacancies/{self.vacancy.slug}/")
        self.assertContains(r, f'href="/uk/?vacancy={self.vacancy.slug}#contacts"')
        form = self.client.get(f"/uk/?vacancy={self.vacancy.slug}").context["form"]
        self.assertEqual(form.initial["type"], Message.Type.VACANCY)
        self.assertEqual(form.initial["text"], "Вакансія: Інженер")
        # closed vacancy is ignored
        self.assertEqual(self.client.get(f"/uk/?vacancy={self.closed.slug}").context["form"].initial, {})
        with translation.override("en"):
            self.assertEqual(self.client.get(f"/en/?vacancy={self.vacancy.slug}").context["form"].initial["text"],
                             "Vacancy: Інженер")

    def test_privacy_uses_settings_text(self):
        self.assertContains(self.client.get("/uk/privacy/"), "буде додано")
        s = SiteSettings.load()
        s.privacy_body_uk = "<h2>Які дані ми збираємо</h2>"
        s.save()
        self.assertContains(self.client.get("/uk/privacy/"), "<h2>Які дані ми збираємо</h2>", html=True)

    def test_contact_form_has_consent_and_privacy_link(self):
        r = self.client.get("/uk/")
        self.assertContains(r, 'name="consent"')
        self.assertContains(r, 'href="/uk/privacy/"')
        self.assertNotContains(r, "---------")

    def test_certificate_link(self):
        from django.core.files.base import ContentFile
        c = Certificate(name="ISO 9001:2015")
        c.file.save("c.pdf", ContentFile(b"%PDF-1.4"), save=True)
        try:
            self.assertContains(self.client.get("/uk/"), c.file.url)
        finally:
            c.file.delete(save=False)


class ErrorPageTests(TestCase):
    def test_500_template_renders_without_request_or_db(self):
        from django.template.loader import render_to_string
        with self.assertNumQueries(0):
            html = render_to_string("500.html")
        self.assertIn("500", html)
        self.assertIn('<html lang="', html)
