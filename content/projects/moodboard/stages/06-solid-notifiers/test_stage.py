"""Stage 6 (quality): Open/Closed and Dependency Inversion with pluggable notifiers."""
import inspect
import unittest

from bloom_test import BloomTestCase
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import Resolver404, resolve

LIST = "/api/pins/boards/"


class RecordingNotifier:
    """Bloom's own fake: it remembers every notify() call."""

    def __init__(self):
        self.sent = []

    def notify(self, user, message):
        self.sent.append((user, message))


class SolidNotifierTests(BloomTestCase):
    def setUp(self):
        User = get_user_model()
        self.riya = User.objects.create(username="riya", email="riya@example.com")
        self.meera = User.objects.create(username="meera", email="meera@example.com")

    def board(self, owner, name: str, is_public: bool = False):
        return self.model("pins", "Board").objects.create(owner=owner, name=name, is_public=is_public)

    def share(self, board, to: str):
        path = f"{LIST}{board.pk}/share/"
        self.require_path(path)
        return self.client.post(path, {"to": to}, content_type="application/json")

    def viewset_class(self):
        try:
            return resolve(f"{LIST}1/share/").func.cls
        except (Resolver404, AttributeError):
            self.fail(
                "Nothing answers at /api/pins/boards/<id>/share/. Add a method share to BoardViewSet with "
                '@action(detail=True, methods=["post"]).'
            )

    def test_01_notifier_interface(self):
        """Notifier is an abstract class, and EmailNotifier and InAppNotifier implement it"""
        Notifier = self.attr("pins.notifications", "Notifier")
        self.assertTrue(
            inspect.isclass(Notifier) and inspect.isabstract(Notifier) and "notify" in getattr(Notifier, "__abstractmethods__", ()),
            "pins/notifications.py: Notifier should inherit from ABC and mark notify(self, user, message) with "
            "@abstractmethod, so nobody can forget to write it.",
        )
        for name in ("EmailNotifier", "InAppNotifier"):
            cls = self.attr("pins.notifications", name)
            self.assertTrue(
                inspect.isclass(cls) and issubclass(cls, Notifier) and not inspect.isabstract(cls),
                f"{name} should be a class that inherits from Notifier and writes its own notify method.",
            )

    def test_02_in_app_notifier(self):
        """InAppNotifier saves a Notification for the user"""
        Notification = self.model("pins", "Notification")
        self.require_fields(Notification, "user", "message", "created_at")
        InAppNotifier = self.attr("pins.notifications", "InAppNotifier")
        InAppNotifier().notify(self.meera, "Riya shared a board with you.")
        self.assertTrue(
            Notification.objects.filter(user=self.meera, message="Riya shared a board with you.").exists(),
            "InAppNotifier().notify(user, message) should create a Notification with that user and message.",
        )

    def test_03_email_notifier(self):
        """EmailNotifier sends one email to the user's address"""
        EmailNotifier = self.attr("pins.notifications", "EmailNotifier")
        EmailNotifier().notify(self.meera, "Riya shared a board with you.")
        self.assertEqual(len(mail.outbox), 1, f"EmailNotifier should send exactly one email, but sent {len(mail.outbox)}. Use send_mail(...).")
        email = mail.outbox[0]
        self.assertEqual(email.to, ["meera@example.com"], f"The email went to {email.to}, not to the user's address (user.email).")
        self.assertIn("Riya shared a board with you.", email.body, "The email's body should contain the message.")

    def test_04_share_board_uses_the_injected_notifier(self):
        """share_board tells the recipient through whatever notifier it is given"""
        share_board = self.attr("pins.services", "share_board")
        board = self.board(self.riya, "Pastel kitchen")
        fake = RecordingNotifier()
        share_board(board=board, recipient=self.meera, notifier=fake)
        self.assertEqual(len(fake.sent), 1, "share_board should call notifier.notify(...) exactly once.")
        user, message = fake.sent[0]
        self.assertEqual(user, self.meera, "share_board should notify the recipient, not someone else.")
        self.assertIn("Pastel kitchen", message, "The message should name the board that was shared.")
        source = self.source_of("pins.services")
        concrete = [word for word in ("EmailNotifier", "InAppNotifier", "send_mail", "Notification.objects") if word in source]
        self.assertFalse(
            concrete,
            f"pins/services.py mentions {', '.join(concrete)}. Dependency Inversion: share_board should only know the "
            "Notifier interface and use the notifier it is given.",
        )

    def test_05_share_endpoint(self):
        """POST /api/pins/boards/<id>/share/ notifies the user in the app and answers 200"""
        board = self.board(self.riya, "Pastel kitchen")
        self.client.force_login(self.riya)
        response = self.share(board, "meera")
        self.assert_status(response, 200, "POST /api/pins/boards/<id>/share/")
        self.assertEqual(self.json_body(response), {"shared_with": "meera"}, 'Answer with {"shared_with": "<username>"}.')
        Notification = self.model("pins", "Notification")
        self.assertTrue(
            Notification.objects.filter(user=self.meera, message__contains="Pastel kitchen").exists(),
            "Meera has no notification about the board. BoardViewSet's notifier should be InAppNotifier() by default.",
        )

    def test_06_viewset_notifier_can_be_swapped(self):
        """The share endpoint uses BoardViewSet.notifier, so a fake can replace it"""
        view_class = self.viewset_class()
        if not hasattr(view_class, "notifier"):
            self.fail("BoardViewSet has no notifier attribute. Add notifier: Notifier = InAppNotifier() to the class.")
        board = self.board(self.riya, "Pastel kitchen")
        self.client.force_login(self.riya)
        fake = RecordingNotifier()
        original = view_class.notifier
        view_class.notifier = fake
        try:
            self.share(board, "meera")
        finally:
            view_class.notifier = original
        self.assertEqual(
            len(fake.sent),
            1,
            "With a fake notifier plugged into BoardViewSet.notifier, sharing did not use it. Pass self.notifier to "
            "share_board instead of creating a notifier inside the method.",
        )

    def test_07_share_errors(self):
        """Sharing with an unknown user is 400, and only the owner may share (403)"""
        board = self.board(self.riya, "Pastel kitchen", is_public=True)
        self.client.force_login(self.riya)
        response = self.share(board, "nobody-by-this-name")
        self.assert_status(response, 400, "sharing with a username that does not exist")
        self.client.force_login(self.meera)
        response = self.share(board, "riya")
        self.assert_status(response, 403, "Meera sharing Riya's public board (use self.get_object(), which checks permissions)")

    def test_08_your_tests_use_a_fake(self):
        """pins/tests.py has its own fake notifier and a test that uses it"""
        Notifier = self.attr("pins.notifications", "Notifier")
        module = self.module("pins.tests")
        fakes = [
            obj for obj in vars(module).values()
            if inspect.isclass(obj) and issubclass(obj, Notifier) and obj.__module__ == module.__name__
        ]
        self.assertTrue(
            fakes,
            "Write a FakeNotifier(Notifier) class in pins/tests.py that remembers what it was asked to send, and a "
            "test that passes it to share_board.",
        )
        source = self.source_of("pins.tests")
        self.assertTrue(
            any(f"{fake.__name__}(" in source for fake in fakes) and "share_board" in source,
            f"pins/tests.py defines {fakes[0].__name__} but no test creates one and calls share_board with it.",
        )
        loaded = unittest.TestLoader().loadTestsFromModule(module)
        self.assertGreaterEqual(loaded.countTestCases(), 4, "pins/tests.py should now have at least 4 tests: your 3 or more, plus the fake-notifier one.")
