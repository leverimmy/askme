import uuid

from django.db import models
from django.urls import reverse
from django.utils import timezone


class Profile(models.Model):
    name = models.CharField("昵称", max_length=30, default="Clever_Jimmy")
    bio = models.CharField("个人简介", max_length=140, default="嗨，有什么想问我的？")
    prompt = models.CharField("输入框提示", max_length=120, default="写下你想问的问题…")
    is_open = models.BooleanField("接收新提问", default=True)
    avatar = models.BinaryField(default=bytes, blank=True)

    def __str__(self):
        return self.name

    @classmethod
    def load(cls):
        profile, _ = cls.objects.get_or_create(pk=1)
        return profile


class QuestionQuerySet(models.QuerySet):
    def active(self):
        return self.filter(hidden=False)

    def published(self):
        return (
            self.active()
            .filter(answered_at__isnull=False)
            .order_by("-answered_at", "-created_at")
        )

    def pending(self):
        return self.active().filter(answered_at__isnull=True)


class Question(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    body = models.TextField("问题", max_length=5000)
    answer = models.TextField("回答", max_length=20000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    answered_at = models.DateTimeField(null=True, blank=True, db_index=True)
    hidden = models.BooleanField(default=False)

    objects = QuestionQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(answer="", answered_at__isnull=True)
                    | (~models.Q(answer="") & models.Q(answered_at__isnull=False))
                ),
                name="answer_and_publication_date_agree",
            ),
        ]

    def __str__(self):
        return self.body[:60]

    def get_absolute_url(self):
        return reverse("detail", args=[self.id])

    def publish(self, answer):
        self.answer = answer
        self.answered_at = self.answered_at or timezone.now()
        self.save(update_fields=["answer", "answered_at"])


class RateLimit(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)

    def __str__(self):
        return self.key[:8]
