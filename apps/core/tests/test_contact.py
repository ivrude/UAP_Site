import smtplib
import time
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail, signing
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings

from apps.contact.forms import TS_SALT
from apps.contact.models import Message
from apps.contact.ratelimit import client_ip


def ts(age=10):
    """A form timestamp as if the page had been rendered ``age`` seconds ago (signature included)."""
    then = time.time() - age
    with mock.patch("time.time", return_value=then):
        return signing.dumps({"t": int(then)}, salt=TS_SALT)


VALID = {"name": "Іван Петренко", "email": "ivan@example.com", "type": "tender",
         "text": "Хочемо обговорити участь у тендері.", "consent": "on", "website": ""}


@override_settings(CONTACT_RECIPIENT="staff@example.com", DEFAULT_FROM_EMAIL="site@example.com",
                   CONTACT_RATE_LIMIT=5, TRUSTED_PROXY_COUNT=0)
class ContactFormTests(TestCase):
    def setUp(self):
        cache.clear()

    def post(self, lang="uk", age=10, ip="10.0.0.1", **overrides):
        data = {**VALID, "ts": ts(age), **overrides}
        return self.client.post(f"/{lang}/contact/", data, REMOTE_ADDR=ip)

    # --- happy path -------------------------------------------------------
    def test_valid_submission_saves_emails_and_redirects(self):
        r = self.post()
        self.assertRedirects(r, "/uk/#form-msg", fetch_redirect_response=False)
        msg = Message.objects.get()
        self.assertEqual((msg.name, msg.type, msg.consent, msg.processed), ("Іван Петренко", "tender", True, False))
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ["staff@example.com"])
        self.assertEqual(email.reply_to, ["ivan@example.com"])
        self.assertEqual(email.subject, "[Сайт] Тендер — Іван Петренко")
        self.assertIn("Хочемо обговорити участь у тендері.", email.body)
        self.assertIn(f"/admin/contact/message/{msg.pk}/change/", email.body)

    def test_success_message_shown_after_redirect(self):
        r = self.client.get(self.post()["Location"])
        self.assertContains(r, 'role="status"')
        self.assertContains(r, "Дякуємо!")

    def test_english_page_success_message(self):
        r = self.client.get(self.post(lang="en")["Location"])
        self.assertContains(r, "Thank you!")
        self.assertEqual(mail.outbox[0].subject, "[Сайт] Тендер — Іван Петренко")  # staff email stays Ukrainian

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get("/uk/contact/").status_code, 405)

    # --- validation -------------------------------------------------------
    def assertRejected(self, response, field):
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Message.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)
        self.assertContains(response, 'role="alert"', status_code=400)
        self.assertIn(field, response.context["form"].errors)
        self.assertContains(response, f'id="id_{field}_error"', status_code=400)

    def test_field_validation(self):
        cases = {
            "name": ["", "І"], "email": ["", "not-an-email"], "type": ["", "other"],
            "text": ["", "коротко", "x" * 5001],
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value[:20]):
                    self.assertRejected(self.post(**{field: value}), field)

    def test_consent_required(self):
        data = {**VALID, "ts": ts()}
        del data["consent"]
        self.assertRejected(self.client.post("/uk/contact/", data), "consent")

    def test_invalid_fields_are_marked_for_assistive_tech(self):
        r = self.post(email="bad")
        self.assertContains(r, 'aria-invalid="true"', status_code=400)
        self.assertContains(r, 'aria-describedby="id_email_error"', status_code=400)
        self.assertContains(r, 'value="Іван Петренко"', status_code=400)  # input kept

    # --- spam protection --------------------------------------------------
    def assertSilentlyDropped(self, response):
        self.assertRedirects(response, "/uk/#form-msg", fetch_redirect_response=False)
        self.assertEqual(Message.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_honeypot(self):
        self.assertSilentlyDropped(self.post(website="http://spam.example"))

    def test_too_fast(self):
        self.assertSilentlyDropped(self.post(age=0))

    def test_forged_timestamp(self):
        self.assertSilentlyDropped(self.client.post("/uk/contact/", {**VALID, "ts": "forged"}))
        self.assertSilentlyDropped(self.client.post("/uk/contact/", VALID))

    def test_expired_timestamp_asks_to_resend(self):
        r = self.post(age=2 * 24 * 3600)
        self.assertEqual(r.status_code, 400)
        self.assertContains(r, "надішліть форму ще раз", status_code=400)
        self.assertEqual(Message.objects.count(), 0)

    @override_settings(CONTACT_RATE_LIMIT=2)
    def test_rate_limit_per_ip(self):
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(self.post().status_code, 302)
        r = self.post()
        self.assertEqual(r.status_code, 429)
        self.assertContains(r, "Забагато звернень", status_code=429)
        self.assertContains(r, 'value="Іван Петренко"', status_code=429)
        self.assertEqual(Message.objects.count(), 2)
        self.assertEqual(self.post(ip="10.0.0.2").status_code, 302)  # another IP is fine

    # --- email robustness -------------------------------------------------
    def test_smtp_failure_keeps_message(self):
        with mock.patch("django.core.mail.EmailMessage.send", side_effect=smtplib.SMTPException("down")), \
                self.assertLogs("apps.contact.views", level="ERROR") as logs:
            r = self.post()
        self.assertRedirects(r, "/uk/#form-msg", fetch_redirect_response=False)
        self.assertEqual(Message.objects.count(), 1)
        self.assertIn("Could not email contact message", logs.output[0])
        self.assertNotContains(self.client.get(r["Location"]), "down")

    def test_header_injection_in_name(self):
        self.post(name="Ivan\r\nBcc: victim@example.com")
        email = mail.outbox[0]
        self.assertNotIn("\n", email.subject)
        self.assertEqual(email.bcc, [])
        self.assertNotIn("Bcc", str(email.message()["Bcc"] or ""))

    @override_settings(CONTACT_RECIPIENT="")
    def test_no_recipient_configured(self):
        with self.assertLogs("apps.contact.notify", level="WARNING"):
            self.assertEqual(self.post().status_code, 302)
        self.assertEqual(Message.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 0)


class ClientIpTests(TestCase):
    def test_remote_addr_by_default(self):
        request = RequestFactory().get("/", REMOTE_ADDR="1.2.3.4", HTTP_X_FORWARDED_FOR="6.6.6.6")
        self.assertEqual(client_ip(request), "1.2.3.4")

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_trusted_proxy_uses_last_forwarded_address(self):
        request = RequestFactory().get("/", REMOTE_ADDR="172.18.0.5", HTTP_X_FORWARDED_FOR="6.6.6.6, 5.6.7.8")
        self.assertEqual(client_ip(request), "5.6.7.8")


class MessageAdminFilterTests(TestCase):
    def test_new_messages_shown_by_default(self):
        Message.objects.create(name="Новий", email="a@example.com", type="tender", text="t" * 10, consent=True)
        Message.objects.create(name="Старий", email="b@example.com", type="tender", text="t" * 10, consent=True,
                               processed=True)
        self.client.force_login(User.objects.create_superuser("admin", "admin@example.com", "pass-12345"))
        r = self.client.get("/admin/contact/message/")
        self.assertContains(r, "Новий")
        self.assertNotContains(r, "Старий")
        self.assertContains(self.client.get("/admin/contact/message/?status=all"), "Старий")
