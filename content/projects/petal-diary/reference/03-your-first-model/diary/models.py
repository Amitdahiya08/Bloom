from django.db import models


class Entry(models.Model):
    """One page of the diary."""

    class Mood(models.TextChoices):
        HAPPY = "happy", "Happy"
        CALM = "calm", "Calm"
        GRATEFUL = "grateful", "Grateful"
        TIRED = "tired", "Tired"
        SAD = "sad", "Sad"

    title = models.CharField(max_length=100)
    body = models.TextField()
    mood = models.CharField(max_length=20, choices=Mood.choices, default=Mood.CALM)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "entries"

    def __str__(self) -> str:
        return self.title
