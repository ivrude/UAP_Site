from django.shortcuts import get_object_or_404, render

from .models import Vacancy


def vacancy_list(request):
    return render(request, "vacancies/list.html", {"vacancies": Vacancy.objects.active()})


def vacancy_detail(request, slug):
    vacancy = get_object_or_404(Vacancy.objects.active(), slug=slug)
    return render(request, "vacancies/detail.html", {"vacancy": vacancy})
