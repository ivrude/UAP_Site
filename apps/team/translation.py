from modeltranslation.translator import TranslationOptions, register

from .models import TeamMember


@register(TeamMember)
class TeamMemberTR(TranslationOptions):
    fields = ("name", "position")
    required_languages = ("uk",)
