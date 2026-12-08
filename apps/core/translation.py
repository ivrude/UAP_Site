from modeltranslation.translator import TranslationOptions, register

from .models import Fact, SiteSettings


@register(SiteSettings)
class SiteSettingsTR(TranslationOptions):
    fields = ("address", "footer_text", "privacy_body")


@register(Fact)
class FactTR(TranslationOptions):
    fields = ("label",)
    required_languages = ("uk",)
