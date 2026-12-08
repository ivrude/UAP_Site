import json
import re
from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.core.models import SiteSettings
from apps.core.seo import json_ld, meta_description
from apps.news.models import NewsPost
from apps.projects.models import Category, Project
from apps.vacancies.models import Vacancy

LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def ld_blocks(html):
    return [json.loads(m) for m in LD.findall(html)]


class SeoDataMixin:
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name_uk="Теплоенергетика", name_en="Heat energy")
        cls.project = Project.objects.create(category=cat, title_uk="Котельня", summary_uk="Анонс проєкту",
                                             body_uk="<p>b</p>", published=True)
        Project.objects.create(category=cat, title_uk="Чернетка", summary_uk="s", body_uk="b", published=False)
        cls.post = NewsPost.objects.create(title_uk="Новина </script><b>", summary_uk="<p>Короткий <b>анонс</b></p>",
                                           body_uk="b", published=True, date=timezone.localdate() - timedelta(days=1))
        Vacancy.objects.create(title_uk="Інженер", summary_uk="s", body_uk="b", active=True)
        Vacancy.objects.create(title_uk="Закрита", summary_uk="s", body_uk="b", active=False)


@override_settings(SEO_INDEX=True, SITE_URL="")
class HeadTagsTests(SeoDataMixin, TestCase):
    def test_canonical_hreflang_og_on_every_page_type(self):
        pages = ["/uk/", "/en/", "/uk/projects/", f"/uk/projects/{self.project.slug}/", "/uk/news/",
                 f"/en/news/{self.post.slug}/", "/uk/vacancies/", "/uk/privacy/"]
        for url in pages:
            with self.subTest(url):
                html = self.client.get(url).content.decode()
                other = url.replace("/uk/", "/en/") if url.startswith("/uk/") else url.replace("/en/", "/uk/")
                self.assertIn(f'<link rel="canonical" href="http://testserver{url}">', html)
                self.assertIn(f'hreflang="{other[1:3]}" href="http://testserver{other}"', html)
                self.assertIn(f'hreflang="{url[1:3]}" href="http://testserver{url}"', html)
                self.assertIn(f'hreflang="x-default" href="http://testserver/{url[4:]}"', html)
                self.assertIn(f'<meta property="og:url" content="http://testserver{url}">', html)
                self.assertIn('<meta property="og:image" content="http://testserver/', html)
                self.assertIn('<meta name="twitter:card" content="summary_large_image">', html)
                self.assertNotIn('name="robots"', html)
                self.assertEqual(html.count('<meta name="description"'), 1)

    def test_canonical_keeps_only_meaningful_query(self):
        html = self.client.get("/uk/projects/?category=teploenerhetyka&utm_source=x").content.decode()
        self.assertIn('rel="canonical" href="http://testserver/uk/projects/?category=teploenerhetyka"', html)
        self.assertIn('hreflang="en" href="http://testserver/en/projects/?category=teploenerhetyka"', html)
        html = self.client.get("/uk/news/?page=1").content.decode()
        self.assertIn('rel="canonical" href="http://testserver/uk/news/"', html)

    @override_settings(SITE_URL="https://example.com")
    def test_site_url_overrides_request_host(self):
        html = self.client.get("/en/").content.decode()
        self.assertIn('<link rel="canonical" href="https://example.com/en/">', html)

    def test_article_og_and_description(self):
        html = self.client.get(f"/uk/news/{self.post.slug}/").content.decode()
        self.assertIn('<meta property="og:type" content="article">', html)
        self.assertIn('<meta name="description" content="Короткий анонс">', html)  # tags stripped
        self.assertIn('<meta property="og:locale" content="uk_UA">', html)
        self.assertIn('<meta property="og:locale:alternate" content="en_US">', html)

    def test_default_og_image_has_size(self):
        html = self.client.get("/uk/").content.decode()
        self.assertIn("og-default", html)
        self.assertIn('<meta property="og:image:width" content="1200">', html)

    def test_404_is_noindex_without_canonical(self):
        r = self.client.get("/uk/nothing-here/")
        self.assertEqual(r.status_code, 404)
        html = r.content.decode()
        self.assertIn('<meta name="robots" content="noindex">', html)
        self.assertNotIn('rel="canonical"', html)


@override_settings(SEO_INDEX=False)
class NoIndexByDefaultTests(TestCase):
    def test_pages_noindex_and_robots_closed(self):
        self.assertIn('<meta name="robots" content="noindex">', self.client.get("/uk/").content.decode())
        r = self.client.get("/robots.txt")
        self.assertEqual(r["Content-Type"], "text/plain; charset=utf-8")
        self.assertEqual(r.content.decode(), "User-agent: *\nDisallow: /\n")


@override_settings(SEO_INDEX=True, SITE_URL="https://example.com")
class RobotsSitemapTests(SeoDataMixin, TestCase):
    def test_robots_open(self):
        body = self.client.get("/robots.txt").content.decode()
        for line in ("Disallow: /admin/", "Disallow: /uk/contact/", "Disallow: /en/contact/",
                     "Sitemap: https://example.com/sitemap.xml"):
            self.assertIn(line, body)
        self.assertNotIn("Disallow: /\n", body)

    def test_sitemap_both_languages_and_only_public(self):
        r = self.client.get("/sitemap.xml")
        self.assertEqual(r.status_code, 200)
        xml = r.content.decode()
        for lang in ("uk", "en"):
            self.assertIn(f"<loc>https://example.com/{lang}/</loc>", xml)
            self.assertIn(f"<loc>https://example.com/{lang}/projects/{self.project.slug}/</loc>", xml)
            self.assertIn(f"<loc>https://example.com/{lang}/news/{self.post.slug}/</loc>", xml)
            self.assertIn(f"<loc>https://example.com/{lang}/privacy/</loc>", xml)
        self.assertIn('hreflang="x-default"', xml)
        self.assertIn("<lastmod>", xml)
        self.assertNotIn("chernetka", xml)
        self.assertNotIn("zakryta", xml)
        self.assertIn("inzhener", xml)


@override_settings(SEO_INDEX=True, SITE_URL="")
class JsonLdTests(SeoDataMixin, TestCase):
    def test_organization_on_home(self):
        s = SiteSettings.load()
        s.phone_primary, s.email, s.linkedin_url = "+380445016178", "info@example.com", "https://linkedin.com/x"
        s.save()
        org = [b for b in ld_blocks(self.client.get("/uk/").content.decode()) if b["@type"] == "Organization"]
        self.assertEqual(len(org), 1)
        self.assertEqual(org[0]["url"], "http://testserver/uk/")
        self.assertEqual(org[0]["telephone"], "+380445016178")
        self.assertEqual(org[0]["sameAs"], ["https://linkedin.com/x"])
        self.assertTrue(org[0]["logo"].startswith("http://testserver/static/"))

    def test_breadcrumbs_and_news_article(self):
        html = self.client.get(f"/uk/news/{self.post.slug}/").content.decode()
        blocks = {b["@type"]: b for b in ld_blocks(html)}
        crumbs = blocks["BreadcrumbList"]["itemListElement"]
        self.assertEqual([c["position"] for c in crumbs], [1, 2, 3])
        self.assertEqual(crumbs[1]["item"], "http://testserver/uk/news/")
        self.assertEqual(blocks["NewsArticle"]["headline"], self.post.title)
        self.assertEqual(blocks["NewsArticle"]["datePublished"], self.post.date.isoformat())

    def test_admin_text_cannot_break_out_of_script(self):
        html = self.client.get(f"/uk/news/{self.post.slug}/").content.decode()
        for block in LD.findall(html):
            self.assertNotIn("</script", block.lower())
            self.assertNotIn("<b>", block)
        self.assertEqual(str(json_ld({"x": "</script>&"})),
                         '<script type="application/ld+json">{"x":"\\u003C/script\\u003E\\u0026"}</script>')


class MetaDescriptionTests(TestCase):
    def test_truncates_at_word_boundary(self):
        text = "слово " * 60
        out = meta_description(text)
        self.assertLessEqual(len(out), 160)
        self.assertTrue(out.endswith("слово…"))

    def test_fallback_and_entities(self):
        self.assertEqual(meta_description("", "Типовий опис"), "Типовий опис")
        self.assertEqual(meta_description("<p>A &amp; B</p>"), "A & B")
