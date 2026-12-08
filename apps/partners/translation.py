from modeltranslation.translator import TranslationOptions, register

from .models import Certificate, Partner


@register(Partner)
class PartnerTR(TranslationOptions):
    fields = ("group",)


@register(Certificate)
class CertificateTR(TranslationOptions):
    fields = ("sub_name",)
