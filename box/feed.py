from django.core.paginator import Paginator
from django.db.models import Q

from .models import Question

PAGE_SIZE = 10


def get_feed(request, *, inbox=False):
    """Only include hidden questions in the authenticated inbox."""
    search = request.GET.get("q", "").strip()[:100]
    items = Question.objects.all()
    if search:
        items = items.filter(Q(body__icontains=search) | Q(answer__icontains=search))

    visible = items.visible()
    answered = ("已回答", Paginator(visible.answered(), PAGE_SIZE))
    pending = ("待回答", Paginator(visible.pending(), PAGE_SIZE))
    if inbox:
        hidden = ("已隐藏", Paginator(items.filter(hidden=True), PAGE_SIZE))
        groups = {"pending": pending, "answered": answered, "hidden": hidden}
    else:
        groups = {
            "all": ("全部", Paginator(visible, PAGE_SIZE)),
            "answered": answered,
            "pending": pending,
        }

    current = request.GET.get("tab")
    if current not in groups:
        current = next(iter(groups))
    _, paginator = groups[current]
    return {
        "tabs": [
            {"key": key, "label": label, "count": pages.count}
            for key, (label, pages) in groups.items()
        ],
        "current": current,
        "search": search,
        "page": paginator.get_page(request.GET.get("page")),
    }
