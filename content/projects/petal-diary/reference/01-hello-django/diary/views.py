from django.http import HttpRequest, HttpResponse


def home(request: HttpRequest) -> HttpResponse:
    return HttpResponse("<h1>Petal Diary</h1><p>Dear diary, my first page is alive.</p>")
