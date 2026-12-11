from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from pins.forms import BoardForm, PinForm
from pins.models import Board


def get_visible_board(user, pk: int) -> Board:
    """A board this user may look at: her own, or anyone's public board. Anything else is a 404."""
    return get_object_or_404(Board.objects.visible_to(user), pk=pk)


def get_own_board(user, pk: int) -> Board:
    """A board this user may change. 404 if she cannot even see it, 403 if she can see it but it is not hers."""
    board = get_visible_board(user, pk)
    if board.owner != user:
        raise PermissionDenied("Only the owner can change this board.")
    return board


@login_required
def home(request: HttpRequest) -> HttpResponse:
    boards = request.user.boards.all()
    notifications = request.user.notifications.all()[:5]
    return render(request, "pins/home.html", {"boards": boards, "notifications": notifications})


def signup(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()  # the form hashes the password for you
            login(request, user)  # signed in straight away, no second step
            return redirect("pins:home")
    else:
        form = UserCreationForm()
    return render(request, "pins/signup.html", {"form": form})


@login_required
def board_create(request: HttpRequest) -> HttpResponse:
    form = BoardForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        board = form.save(commit=False)
        board.owner = request.user
        board.save()
        return redirect("pins:board-detail", pk=board.pk)
    return render(request, "pins/board_form.html", {"form": form})


@login_required
def board_detail(request: HttpRequest, pk: int) -> HttpResponse:
    board = get_visible_board(request.user, pk)
    is_owner = board.owner == request.user
    return render(request, "pins/board_detail.html", {"board": board, "is_owner": is_owner})


@login_required
def pin_create(request: HttpRequest, pk: int) -> HttpResponse:
    board = get_own_board(request.user, pk)
    form = PinForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        pin = form.save(commit=False)
        pin.board = board
        pin.save()
        return redirect("pins:board-detail", pk=board.pk)
    return render(request, "pins/pin_form.html", {"form": form, "board": board})
