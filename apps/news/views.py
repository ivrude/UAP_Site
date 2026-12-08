from django.shortcuts import get_object_or_404, render
from django.views.generic import ListView

from .models import NewsPost


class NewsListView(ListView):
    template_name = "news/list.html"
    context_object_name = "posts"
    paginate_by = 9

    def get_queryset(self):
        return NewsPost.objects.published()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        page = ctx["page_obj"]
        ctx["elided"] = page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1)
        return ctx


def news_detail(request, slug):
    post = get_object_or_404(NewsPost.objects.published(), slug=slug)
    others = NewsPost.objects.published().exclude(pk=post.pk)[:3]
    return render(request, "news/detail.html", {"post": post, "others": others})
