"""
Spotlight's durable data: creators, posts, who follows whom, and notifications.

Fast-changing numbers (views, likes, trending scores) live in Redis, not here.
"""
from django.db import models


class Creator(models.Model):
    handle = models.SlugField(max_length=30, unique=True)
    display_name = models.CharField(max_length=60)

    def __str__(self) -> str:
        return f"@{self.handle}"


class Post(models.Model):
    creator = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name="posts")
    title = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return self.title


class Follow(models.Model):
    follower = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name="following")
    creator = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name="followers")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["follower", "creator"], name="follow_once")]

    def __str__(self) -> str:
        return f"{self.follower} follows {self.creator}"


class Notification(models.Model):
    recipient = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name="notifications")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="notifications")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        # A task may run twice (at-least-once delivery). This makes the second run harmless.
        constraints = [models.UniqueConstraint(fields=["recipient", "post"], name="notify_once_per_post")]

    def __str__(self) -> str:
        return f"{self.recipient}: {self.post}"
