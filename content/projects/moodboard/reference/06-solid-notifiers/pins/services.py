"""Moodboard's business rules. They depend on the Notifier interface, never on one concrete notifier."""
from django.contrib.auth.models import User

from pins.models import Board
from pins.notifications import Notifier


def share_board(*, board: Board, recipient: User, notifier: Notifier) -> None:
    """Tell the recipient that the board's owner shared it with them."""
    message = f'{board.owner.username} shared the board "{board.name}" with you.'
    notifier.notify(recipient, message)
