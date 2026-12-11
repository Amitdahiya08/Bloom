"""
Spotlight's durable data: creators and their posts.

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
