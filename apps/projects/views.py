from django.shortcuts import get_object_or_404, render

from .models import Category, Project


def project_list(request):
    projects = Project.objects.published().select_related("category")
    categories = Category.objects.filter(projects__published=True).distinct()
    current = None
    slug = request.GET.get("category")
    if slug:
        current = get_object_or_404(categories, slug=slug)
        projects = projects.filter(category=current)
    return render(request, "projects/list.html", {
        "projects": projects, "categories": categories, "current_category": current,
    })


def project_detail(request, slug):
    project = get_object_or_404(Project.objects.published().select_related("category"), slug=slug)
    others = Project.objects.published().exclude(pk=project.pk).select_related("category")[:3]
    return render(request, "projects/detail.html", {
        "project": project, "images": project.images.all(), "others": others,
    })
