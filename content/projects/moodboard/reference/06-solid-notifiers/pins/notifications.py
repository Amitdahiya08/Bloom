"""Ways to tell a user something. Add a new way (SMS, push) by adding a class: no existing code changes."""
from abc import ABC, abstractmethod

from django.contrib.auth.models import User
from django.core.mail import send_mail

from pins.models import Notification


class Notifier(ABC):
    """The small interface every notifier keeps: one method, notify."""

    @abstractmethod
    def notify(self, user: User, message: str) -> None:
        """Tell this user this message."""


class InAppNotifier(Notifier):
    """Saves the message so it shows up on the user's Moodboard home page."""

    def notify(self, user: User, message: str) -> None:
        Notification.objects.create(user=user, message=message)


class EmailNotifier(Notifier):
    """Sends the message by email, using Django's email settings."""

    def notify(self, user: User, message: str) -> None:
        if not user.email:
            return  # nowhere to send it
        send_mail(subject="News from Moodboard", message=message, from_email=None, recipient_list=[user.email])
