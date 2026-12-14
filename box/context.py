from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse

from .models import Profile


def site(request):
    profile = Profile.load()
    avatar = reverse("avatar") if profile.avatar else static("art/avatar.jpg")
    return {"profile": profile, "avatar_url": avatar, "blog_url": settings.BLOG_URL}
