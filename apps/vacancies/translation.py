from modeltranslation.translator import TranslationOptions, register

from .models import Vacancy


@register(Vacancy)
class VacancyTR(TranslationOptions):
    fields = ("title", "summary", "body")
    required_languages = ("uk",)
