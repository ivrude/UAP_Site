from modeltranslation.translator import TranslationOptions, register

from .models import Category, Project, ProjectImage


@register(Category)
class CategoryTR(TranslationOptions):
    fields = ("name",)
    required_languages = ("uk",)


@register(Project)
class ProjectTR(TranslationOptions):
    fields = ("title", "summary", "body", "cover_alt")
    required_languages = {"uk": ("title", "summary", "body")}


@register(ProjectImage)
class ProjectImageTR(TranslationOptions):
    fields = ("caption",)
    required_languages = ("uk",)
