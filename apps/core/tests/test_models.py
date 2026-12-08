from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import translation

from apps.contact.models import Message
from apps.core.models import Fact, SiteSettings
from apps.news.models import NewsPost
from apps.partners.models import Certificate, Partner
from apps.projects.models import Category, Project
from apps.vacancies.models import Vacancy


class SiteSettingsTests(TestCase):
    def test_singleton(self):
        a = SiteSettings.load()
        b = SiteSettings(phone_primary="+380")
        b.save()
        self.assertEqual(a.pk, 1)
        self.assertEqual(b.pk, 1)
        self.assertEqual(SiteSettings.objects.count(), 1)
        b.delete()
        self.assertEqual(SiteSettings.objects.count(), 1)

    def test_facts_ordered(self):
        s = SiteSettings.load()
        Fact.objects.create(settings=s, value="40+", label_uk="проєктів", order=2)
        Fact.objects.create(settings=s, value="2003", label_uk="рік заснування", order=1)
        self.assertEqual([f.value for f in s.facts.all()], ["2003", "40+"])


class PublishFilterTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name_uk="Категорія")
        common = dict(category=cat, summary_uk="s", body_uk="b")
        self.visible = Project.objects.create(title_uk="Видимий", published=True, **common)
        self.draft = Project.objects.create(title_uk="Чернетка", **common)

    def test_projects_default_to_draft(self):
        self.assertFalse(self.draft.published)
        self.assertEqual(list(Project.objects.published()), [self.visible])

    def test_news_published(self):
        NewsPost.objects.create(title_uk="Чернетка", summary_uk="s", body_uk="b")
        post = NewsPost.objects.create(title_uk="Новина", summary_uk="s", body_uk="b", published=True)
        self.assertEqual(list(NewsPost.objects.published()), [post])

    def test_vacancies_active(self):
        Vacancy.objects.create(title_uk="Закрита", summary_uk="s", body_uk="b")
        open_ = Vacancy.objects.create(title_uk="Інженер", summary_uk="s", body_uk="b", active=True)
        self.assertEqual(list(Vacancy.objects.active()), [open_])

    def test_partners_active(self):
        Partner.objects.create(name="Hidden", active=False)
        shown = Partner.objects.create(name="Shown")
        self.assertEqual(list(Partner.objects.active()), [shown])


class TranslationFallbackTests(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(name_uk="Теплоенергетика", name_en="Heat energy")
        self.project = Project.objects.create(
            category=self.cat, title_uk="Назва", summary_uk="Анонс", body_uk="<p>Текст</p>"
        )

    def test_english_falls_back_to_ukrainian(self):
        with translation.override("en"):
            self.assertEqual(self.project.title, "Назва")
            self.assertEqual(self.project.body, "<p>Текст</p>")

    def test_english_used_when_filled(self):
        self.project.title_en = "Title"
        self.project.save()
        with translation.override("en"):
            self.assertEqual(self.project.title, "Title")
            self.assertEqual(self.cat.name, "Heat energy")
        with translation.override("uk"):
            self.assertEqual(self.project.title, "Назва")


class ValidationTests(TestCase):
    def test_cover_requires_alt(self):
        cat = Category.objects.create(name_uk="К")
        p = Project(category=cat, title_uk="Т", summary_uk="s", body_uk="b",
                    cover=SimpleUploadedFile("x.png", b"x"))
        with self.assertRaises(ValidationError) as ctx:
            p.clean()
        self.assertIn("cover_alt_uk", ctx.exception.message_dict)

    def test_certificate_only_pdf(self):
        cert = Certificate(name="ISO 9001:2015", file=SimpleUploadedFile("cert.docx", b"x"))
        with self.assertRaises(ValidationError) as ctx:
            cert.full_clean()
        self.assertIn("file", ctx.exception.message_dict)

    def test_certificate_size_limit(self):
        big = SimpleUploadedFile("cert.pdf", b"0" * (10 * 1024 * 1024 + 1))
        with self.assertRaises(ValidationError) as ctx:
            Certificate(name="ISO", file=big).full_clean()
        self.assertIn("file", ctx.exception.message_dict)

    def test_partner_logo_extensions(self):
        with self.assertRaises(ValidationError):
            Partner(name="P", logo=SimpleUploadedFile("logo.gif", b"x")).full_clean()
        Partner(name="P", logo=SimpleUploadedFile("logo.svg", b"<svg/>")).full_clean()

    def test_message_type_choices(self):
        self.assertEqual(
            [c for c, _ in Message.Type.choices],
            ["tender", "equipment_services", "partnership", "vacancy"],
        )
