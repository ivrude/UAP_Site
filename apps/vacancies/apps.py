from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class VacanciesConfig(AppConfig):
    name = "apps.vacancies"
    verbose_name = _("Вакансії")
