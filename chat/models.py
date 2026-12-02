from django.conf import settings
from django.db import models


class Thread(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="threads")
    title = models.CharField(max_length=120, default="New chat")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class Message(models.Model):
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10)  # "user" or "assistant"
    content = models.TextField()
    sources = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class Document(models.Model):
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name="documents")
    name = models.CharField(max_length=255)
    chunks = models.PositiveIntegerField(default=0)
    skipped = models.PositiveIntegerField(default=0)
