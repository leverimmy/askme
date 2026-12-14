from django.core.paginator import Paginator
from django.db.models import Q
from django.http import QueryDict
from django.urls import reverse

from .models import Question

PAGE_SIZE = 10


def feed_params(request):
    """Carry only the search and page between the list and the editor."""
    params = QueryDict(mutable=True)
    if search := request.GET.get("q", "").strip()[:100]:
        params["q"] = search
    if page := request.GET.get("page"):
        params["page"] = page
    return params


def get_feed(request, *, inbox=False):
    params = feed_params(request)
    items = Question.objects.all()
    if search := params.get("q"):
        items = items.filter(Q(body__icontains=search) | Q(answer__icontains=search))

    published = Paginator(items.published(), PAGE_SIZE)
    if not inbox:
        return {"params": params, "page": published.get_page(params.get("page"))}

    groups = {
        "inbox": ("待回答", Paginator(items.pending(), PAGE_SIZE)),
        "inbox-answered": ("已回答", published),
        "inbox-hidden": ("已隐藏", Paginator(items.filter(hidden=True), PAGE_SIZE)),
    }
    current = request.resolver_match.url_name
    _, paginator = groups[current]
    return {
        "tabs": [
            {
                "url": reverse(route, query={"q": search} if search else None),
                "active": route == current,
                "label": label,
                "count": pages.count,
            }
            for route, (label, pages) in groups.items()
        ],
        "current": current,
        "params": params,
        "page": paginator.get_page(params.get("page")),
    }
