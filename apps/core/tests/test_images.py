import io
import shutil
import tempfile

from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.template import Context, Template
from django.test import TestCase, override_settings
from PIL import Image

from apps.core.images import LOGO_WIDTHS, PHOTO_WIDTHS, rendition_name
from apps.partners.models import Certificate, Partner
from apps.projects.models import Category, Project


def image_bytes(size=(3000, 2000), fmt="JPEG", mode="RGB", orientation=None, color=(200, 30, 30)):
    img = Image.new(mode, size, color)
    out = io.BytesIO()
    kwargs = {}
    if orientation:
        exif = Image.Exif()
        exif[0x0112] = orientation   # Orientation
        exif[0x010F] = "TestCam"     # Make
        exif[0x0131] = "Secret"      # Software
        kwargs["exif"] = exif
    img.save(out, fmt, **kwargs)
    return out.getvalue()


def upload(name, data, ctype="application/octet-stream"):
    return SimpleUploadedFile(name, data, content_type=ctype)


class MediaTestCase(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        self.category = Category.objects.create(name_uk="К")

    def project(self, cover):
        return Project(category=self.category, title_uk="Т", summary_uk="s", body_uk="b",
                       cover=cover, cover_alt_uk="Опис")


class ImageProcessingTests(MediaTestCase):
    def test_upload_is_rotated_stripped_resized_and_gets_renditions(self):
        p = self.project(upload("Фото об'єкта.JPG", image_bytes(orientation=6)))
        p.full_clean()
        p.save()
        self.assertTrue(p.cover.name.startswith("projects/covers/foto-obiekta-"))
        self.assertTrue(p.cover.name.endswith(".jpg"))
        with default_storage.open(p.cover.name) as fh, Image.open(fh) as stored:
            self.assertEqual(stored.size, (1707, 2560))      # rotated to portrait, longest side 2560
            self.assertEqual(len(stored.getexif()), 0)        # no EXIF (camera, software, GPS…)
        for width in PHOTO_WIDTHS:
            with default_storage.open(rendition_name(p.cover.name, width)) as fh, Image.open(fh) as r:
                self.assertEqual(r.format, "WEBP")
                self.assertEqual(r.width, width)

    def test_small_image_is_not_upscaled(self):
        p = self.project(upload("small.png", image_bytes((300, 200), "PNG")))
        p.save()
        with default_storage.open(rendition_name(p.cover.name, 1600)) as fh, Image.open(fh) as r:
            self.assertEqual(r.size, (300, 200))

    def test_png_transparency_kept(self):
        p = self.project(upload("logo.png", image_bytes((800, 400), "PNG", "RGBA", color=(0, 0, 0, 0))))
        p.save()
        self.assertTrue(p.cover.name.endswith(".png"))
        with default_storage.open(rendition_name(p.cover.name, 480)) as fh, Image.open(fh) as r:
            self.assertEqual(r.mode, "RGBA")

    def assertInvalid(self, obj, field, code):
        with self.assertRaises(ValidationError) as ctx:
            obj.full_clean()
        self.assertIn(field, ctx.exception.error_dict)
        self.assertIn(code, [e.code for e in ctx.exception.error_dict[field]])

    def test_fake_image_rejected(self):
        self.assertInvalid(self.project(upload("photo.jpg", b"<?php echo 'hi'; ?>")), "cover", "invalid_image")

    def test_disallowed_format_rejected(self):
        self.assertInvalid(self.project(upload("anim.jpg", image_bytes((50, 50), "GIF", "P"))), "cover",
                           "invalid_format")

    def test_too_many_pixels_rejected(self):
        self.assertInvalid(self.project(upload("huge.png", image_bytes((7000, 6000), "PNG", "L", color=0))),
                           "cover", "too_many_pixels")


class FileCleanupTests(MediaTestCase):
    def files_of(self, name, widths=PHOTO_WIDTHS):
        return [name, *(rendition_name(name, w) for w in widths)]

    def test_replaced_cover_is_deleted(self):
        p = self.project(upload("a.jpg", image_bytes((1000, 800))))
        p.save()
        old = self.files_of(p.cover.name)
        p.cover = upload("b.jpg", image_bytes((1000, 800)))
        with self.captureOnCommitCallbacks(execute=True):
            p.save()
        self.assertFalse(any(default_storage.exists(f) for f in old))
        self.assertTrue(all(default_storage.exists(f) for f in self.files_of(p.cover.name)))

    def test_deleted_object_files_removed(self):
        p = self.project(upload("a.jpg", image_bytes((1000, 800))))
        p.save()
        files = self.files_of(p.cover.name)
        with self.captureOnCommitCallbacks(execute=True):
            p.delete()
        self.assertFalse(any(default_storage.exists(f) for f in files))

    def test_certificate_file_removed_on_delete(self):
        c = Certificate(name="ISO", file=upload("c.pdf", b"%PDF-1.4\n%%EOF"))
        c.full_clean()
        c.save()
        name = c.file.name
        with self.captureOnCommitCallbacks(execute=True):
            c.delete()
        self.assertFalse(default_storage.exists(name))

    def test_rebuild_images_command(self):
        p = self.project(upload("a.jpg", image_bytes((1000, 800))))
        p.save()
        default_storage.delete(rendition_name(p.cover.name, 480))
        call_command("rebuild_images", stdout=io.StringIO())
        self.assertTrue(default_storage.exists(rendition_name(p.cover.name, 480)))


SAFE_SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><defs><linearGradient id="g"/></defs>' \
           b'<rect width="10" height="10" style="fill:url(#g)"/><use href="#g"/></svg>'
UNSAFE_SVGS = {
    "script": b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
    "onload": b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>',
    "js-href": b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
               b'<a xlink:href="javascript:alert(1)"><text>x</text></a></svg>',
    "external": b'<svg xmlns="http://www.w3.org/2000/svg"><image href="https://evil.example/x.png"/></svg>',
    "foreignObject": b'<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><div/></foreignObject></svg>',
    "entity": b'<!DOCTYPE svg [<!ENTITY a "aaaa">]><svg xmlns="http://www.w3.org/2000/svg">&a;</svg>',
    "css-url": b'<svg xmlns="http://www.w3.org/2000/svg"><style>rect{fill:url( "https://evil.example/x" )}</style></svg>',
    "not-svg": b'<html><body>hi</body></html>',
    "animate-href": b'<svg xmlns="http://www.w3.org/2000/svg"><a><animate attributeName="href" '
                    b'values="java&#9;script:alert(1)"/><text>x</text></a></svg>',
    "set-handler": b'<svg xmlns="http://www.w3.org/2000/svg"><set attributeName="onmouseover" to="alert(1)"/></svg>',
    "utf16-doctype": ('<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE svg [<!ENTITY a "b">]>'
                      '<svg xmlns="http://www.w3.org/2000/svg"><text>&a;</text></svg>').encode("utf-16"),
    "latin1-declared": b'<?xml version="1.0" encoding="ISO-8859-1"?><svg xmlns="http://www.w3.org/2000/svg"/>',
    "xml-stylesheet": b'<?xml-stylesheet href="https://evil.example/x.xsl" type="text/xsl"?>'
                      b'<svg xmlns="http://www.w3.org/2000/svg"/>',
    "tab-in-scheme": b'<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(#a)" '
                     b'filter="java&#10;script:alert(1)"/></svg>',
    "vbscript": b'<svg xmlns="http://www.w3.org/2000/svg"><a href="vbscript:x"><text>x</text></a></svg>',
}


class UploadValidationTests(MediaTestCase):
    def test_safe_svg_logo_accepted_without_renditions(self):
        p = Partner(name="P", logo=upload("logo.svg", SAFE_SVG))
        p.full_clean()
        p.save()
        self.assertTrue(p.logo.name.endswith(".svg"))
        self.assertFalse(default_storage.exists(rendition_name(p.logo.name, 200)))

    def test_unsafe_svgs_rejected(self):
        for label, data in UNSAFE_SVGS.items():
            with self.subTest(label), self.assertRaises(ValidationError):
                Partner(name="P", logo=upload("logo.svg", data)).full_clean()

    def test_raster_logo_gets_logo_renditions(self):
        p = Partner(name="P", logo=upload("logo.png", image_bytes((1200, 300), "PNG")))
        p.full_clean()
        p.save()
        for w in LOGO_WIDTHS:
            self.assertTrue(default_storage.exists(rendition_name(p.logo.name, w)))

    def test_pdf_checked_by_content(self):
        Certificate(name="ISO", file=upload("ok.pdf", b"%PDF-1.7\n...")).full_clean()
        with self.assertRaises(ValidationError) as ctx:
            Certificate(name="ISO", file=upload("fake.pdf", b"MZ\x90\x00 not a pdf")).full_clean()
        self.assertIn("invalid_pdf", [e.code for e in ctx.exception.error_dict["file"]])


class PictureTagTests(MediaTestCase):
    def render(self, tpl, **ctx):
        return Template("{% load site_tags %}" + tpl).render(Context(ctx))

    def test_srcset_sizes_and_lazy(self):
        p = self.project(upload("a.jpg", image_bytes((2000, 1000))))
        p.save()
        html = self.render('{% picture p.cover p.cover_alt sizes="50vw" %}', p=p)
        for w in PHOTO_WIDTHS:
            self.assertIn(f".w{w}.webp {w}w", html)
        self.assertIn('sizes="50vw"', html)
        self.assertIn('loading="lazy"', html)
        self.assertIn('alt="Опис"', html)
        self.assertNotIn("fetchpriority", html)

    def test_eager_first_screen(self):
        p = self.project(upload("a.jpg", image_bytes((2000, 1000))))
        p.save()
        html = self.render("{% picture p.cover 'x' eager=True %}", p=p)
        self.assertIn('fetchpriority="high"', html)
        self.assertNotIn("loading=", html)

    def test_alt_is_always_present_and_escaped(self):
        p = self.project(upload("a.jpg", image_bytes((600, 400))))
        p.save()
        self.assertIn('alt=""', self.render("{% picture p.cover '' %}", p=p))
        self.assertIn('alt="&quot;&gt;&lt;script&gt;"', self.render("{% picture p.cover a %}", p=p, a='"><script>'))

    def test_svg_has_no_srcset(self):
        partner = Partner(name="P", logo=upload("l.svg", SAFE_SVG))
        partner.save()
        html = self.render("{% picture p.logo p.name kind='logo' css='' %}", p=partner)
        self.assertNotIn("srcset", html)
        self.assertNotIn('class=', html)
