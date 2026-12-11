from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render


@login_required
def home(request: HttpRequest) -> HttpResponse:
    return render(request, "pins/home.html")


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
