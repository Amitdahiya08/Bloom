"""Moodboard's own tests. Run them with: uv run python manage.py test pins"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from pins.models import Board
from pins.notifications import Notifier
from pins.services import share_board


class BoardPageTests(TestCase):
    def setUp(self):
        # No passwords needed: force_login() signs a user in without one, and skips slow hashing.
        self.riya = User.objects.create(username="riya")
        self.meera = User.objects.create(username="meera")

    def test_signed_out_visitor_is_sent_to_login(self):
        # Act
        response = self.client.get(reverse("pins:home"))
        # Assert
        self.assertRedirects(response, "/accounts/login/?next=/pins/")

    def test_home_lists_only_my_boards(self):
        # Arrange
        Board.objects.create(owner=self.riya, name="Pastel kitchen")
        Board.objects.create(owner=self.meera, name="Meera secret plans")
        self.client.force_login(self.riya)
        # Act
        response = self.client.get(reverse("pins:home"))
        # Assert
        self.assertContains(response, "Pastel kitchen")
        self.assertNotContains(response, "Meera secret plans")

    def test_someone_elses_private_board_is_404(self):
        board = Board.objects.create(owner=self.meera, name="Meera secret plans")
        self.client.force_login(self.riya)

        response = self.client.get(reverse("pins:board-detail", args=[board.pk]))

        self.assertEqual(response.status_code, 404)


class BoardApiTests(TestCase):
    def setUp(self):
        # No passwords needed: force_login() signs a user in without one, and skips slow hashing.
        self.riya = User.objects.create(username="riya")
        self.meera = User.objects.create(username="meera")

    def test_create_board_belongs_to_logged_in_user(self):
        self.client.force_login(self.riya)

        response = self.client.post(
            "/api/pins/boards/", {"name": "Lilac bedroom", "owner": "meera"}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Board.objects.get(name="Lilac bedroom").owner, self.riya)

    def test_stranger_cannot_change_public_board(self):
        board = Board.objects.create(owner=self.meera, name="Meera public garden", is_public=True)
        self.client.force_login(self.riya)

        response = self.client.patch(
            f"/api/pins/boards/{board.pk}/", {"name": "hacked"}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 403)
        board.refresh_from_db()
        self.assertEqual(board.name, "Meera public garden")

    def test_signed_out_caller_gets_401(self):
        response = self.client.get("/api/pins/boards/")

        self.assertEqual(response.status_code, 401)


class FakeNotifier(Notifier):
    """A stand-in notifier for tests: it only remembers what it was asked to send."""

    def __init__(self):
        self.sent = []

    def notify(self, user, message):
        self.sent.append((user, message))


class ShareBoardTests(TestCase):
    def test_share_board_notifies_the_recipient(self):
        riya = User.objects.create(username="riya")
        meera = User.objects.create(username="meera")
        board = Board.objects.create(owner=riya, name="Pastel kitchen")
        fake = FakeNotifier()

        share_board(board=board, recipient=meera, notifier=fake)

        self.assertEqual(len(fake.sent), 1)
        user, message = fake.sent[0]
        self.assertEqual(user, meera)
        self.assertIn("Pastel kitchen", message)
