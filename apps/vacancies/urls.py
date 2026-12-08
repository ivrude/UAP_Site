from django.urls import path

from . import views

app_name = "vacancies"

urlpatterns = [
    path("", views.vacancy_list, name="list"),
    path("<slug:slug>/", views.vacancy_detail, name="detail"),
]
