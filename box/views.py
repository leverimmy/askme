from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .feed import feed_params, get_feed
from .forms import AnswerForm, AskForm, OwnerLoginForm, ProfileForm
from .limits import rate_limited
from .models import Profile, Question


@require_safe
def home(request):
    return render(request, "home.html", get_feed(request))


@transaction.atomic
def submit_question(form) -> bool:
    # Check openness and duplicates in the same transaction as the insert.
    if not Profile.load().is_open:
        form.add_error(None, "提问箱暂时关闭了。")
        return False
    recent = timezone.now() - timedelta(minutes=2)
    duplicates = Question.objects.active().filter(
        body=form.cleaned_data["body"], created_at__gte=recent
    )
    # A different response for duplicates would reveal the existence of a private question.
    if not duplicates.exists():
        form.save()
    return True


@require_http_methods(["GET", "HEAD", "POST"])
def new_question(request):
    form = AskForm(request.POST if request.method == "POST" else None)
    status = 200
    if request.method == "POST":
        if rate_limited(request, "ask", settings.ASK_LIMIT):
            form.add_error(None, "提问太频繁了，请在 10 分钟后再试。")
            status = 429
        elif form.is_valid() and submit_question(form):
            messages.success(request, "已匿名发送，箱主回答后才会公开。")
            return redirect("home")

    return render(
        request, "new.html", {"form": form, "params": feed_params(request)}, status=status
    )


@never_cache
@require_safe
def detail(request, pk):
    questions = (
        Question.objects.active()
        if request.user.is_authenticated
        else Question.objects.published()
    )
    question = get_object_or_404(questions, pk=pk)
    return render(request, "detail.html", {"question": question})


@require_safe
def avatar(request):
    data = Profile.load().avatar
    if not data:
        raise Http404
    return HttpResponse(data, content_type="image/webp")


class OwnerLogin(LoginView):
    template_name = "login.html"
    authentication_form = OwnerLoginForm

    def post(self, request, *args, **kwargs):
        if rate_limited(request, "login", settings.LOGIN_LIMIT):
            return self.render_to_response(
                self.get_context_data(form=self.authentication_form(request), limited=True),
                status=429,
            )
        return super().post(request, *args, **kwargs)


@login_required
@never_cache
@require_safe
def inbox(request):
    return render(request, "inbox.html", get_feed(request, inbox=True))


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def answer(request, pk):
    question = get_object_or_404(Question.objects.active(), pk=pk)
    form = AnswerForm(
        request.POST if request.method == "POST" else None,
        initial={"answer": question.answer},
    )
    if request.method == "POST" and form.is_valid():
        question.publish(form.cleaned_data["answer"])
        messages.success(request, "回答已公开。")
        return redirect(question)
    return render(request, "answer.html", {"question": question, "form": form})


@login_required
@require_POST
def moderate(request, pk, action):
    question = get_object_or_404(Question, pk=pk)
    destination = "inbox-answered" if question.answered_at else "inbox"
    if question.hidden:
        destination = "inbox-hidden"
    if action == "delete":
        question.delete()
        messages.success(request, "问题已永久删除。")
    elif action in ("hide", "restore"):
        question.hidden = action == "hide"
        question.save(update_fields=["hidden"])
        if question.hidden:
            messages.success(request, "问题已隐藏。")
        elif question.answered_at:
            messages.success(request, "问题已恢复公开。")
        else:
            messages.success(request, "问题已移回待回答。")
    else:
        raise Http404
    return redirect(destination)


@login_required
@require_http_methods(["GET", "POST"])
def preferences(request):
    form = ProfileForm(
        data=request.POST if request.method == "POST" else None,
        files=request.FILES or None,
        instance=Profile.load(),
    )
    if form.is_valid():
        form.save()
        messages.success(request, "设置已保存。")
        return redirect("home")
    return render(request, "settings.html", {"form": form})
