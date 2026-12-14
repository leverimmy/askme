from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("new", views.new_question, name="new"),
    path("q/<uuid:pk>/", views.detail, name="detail"),
    path("avatar.webp", views.avatar, name="avatar"),
    path("login/", views.OwnerLogin.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("inbox/", views.inbox, name="inbox"),
    path("inbox/answered/", views.inbox, name="inbox-answered"),
    path("inbox/hidden/", views.inbox, name="inbox-hidden"),
    path("inbox/<uuid:pk>/answer/", views.answer, name="answer"),
    path("inbox/<uuid:pk>/<slug:action>/", views.moderate, name="moderate"),
    path("settings/", views.preferences, name="settings"),
]
