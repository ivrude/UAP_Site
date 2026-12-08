from django.test import SimpleTestCase, TestCase

from apps.core.slugs import make_slug, transliterate
from apps.projects.models import Category, Project


class TransliterationTests(SimpleTestCase):
    """Examples from the official KMU Resolution No. 55 table."""

    def test_official_examples(self):
        cases = {
            "Алушта": "Alushta", "Згорани": "Zghorany", "Розгон": "Rozghon",
            "Єнакієве": "Yenakiieve", "Наталія": "Nataliia", "Їжакевич": "Yizhakevych",
            "Кадіївка": "Kadiivka", "Йосипівка": "Yosypivka", "Стрий": "Stryi",
            "Хотин": "Khotyn", "Щербухи": "Shcherbukhy", "Юрій": "Yurii",
            "Корюківка": "Koriukivka", "Яготин": "Yahotyn", "Ічня": "Ichnia",
            "Знам'янка": "Znamianka", "Ґалаґан": "Galagan", "Короп'є": "Koropie",
        }
        for src, expected in cases.items():
            with self.subTest(src=src):
                self.assertEqual(transliterate(src), expected)

    def test_word_start_inside_phrase(self):
        self.assertEqual(transliterate("Нова Ювілейна"), "Nova Yuvileina")

    def test_make_slug(self):
        self.assertEqual(make_slug("Радіаційний контроль ПКТІВ-120Н"), "radiatsiinyi-kontrol-pktiv-120n")
        self.assertEqual(make_slug("Chornobyl Zone 2024"), "chornobyl-zone-2024")
        self.assertEqual(make_slug("«»—!"), "")


class UniqueSlugTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name_uk="Атомна енергетика")

    def make(self, title, **kw):
        return Project.objects.create(category=self.category, title_uk=title, summary_uk="s", body_uk="b", **kw)

    def test_category_slug_from_ukrainian_name(self):
        self.assertEqual(self.category.slug, "atomna-enerhetyka")

    def test_collisions_get_suffix(self):
        self.assertEqual(self.make("Щит").slug, "shchyt")
        self.assertEqual(self.make("Щит").slug, "shchyt-2")
        self.assertEqual(self.make("Щит").slug, "shchyt-3")

    def test_manual_slug_kept_and_not_regenerated_on_save(self):
        p = self.make("Проєкт", slug="custom")
        p.title_uk = "Інша назва"
        p.save()
        p.refresh_from_db()
        self.assertEqual(p.slug, "custom")

    def test_slug_ignores_english_title(self):
        self.assertEqual(self.make("Датчик", title_en="Sensor").slug, "datchyk")

    def test_unsluggable_title_falls_back(self):
        self.assertEqual(self.make("!!!").slug, "item")
