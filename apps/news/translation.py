from modeltranslation.translator import TranslationOptions, register

from .models import NewsPost


@register(NewsPost)
class NewsPostTR(TranslationOptions):
    fields = ("title", "summary", "body", "cover_alt")
    required_languages = {"uk": ("title", "summary", "body")}
