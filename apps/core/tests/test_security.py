from django.test import TestCase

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
