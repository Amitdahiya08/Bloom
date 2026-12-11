"""Stage 4: API permissions and tokens. IsOwnerOrReadOnly guards writes; tokens let apps log in."""
from types import SimpleNamespace

from bloom_test import BloomTestCase
from django.apps import apps
from django.contrib.auth import get_user_model

LIST = "/api/pins/boards/"
PASSWORD = "petal-pass-2026"


class PermissionsAndTokensTests(BloomTestCase):
    def setUp(self):
        User = get_user_model()
        self.riya = User.objects.create(username="riya")
        self.meera = User.objects.create(username="meera")

    def board(self, owner, name: str, is_public: bool = False):
        return self.model("pins", "Board").objects.create(owner=owner, name=name, is_public=is_public)

    def call(self, method: str, path: str, data=None, **extra):
        self.require_path(path)
        return getattr(self.client, method)(path, data=data, content_type="application/json", **extra)

    def require_authtoken(self):
        if not apps.is_installed("rest_framework.authtoken"):
            self.fail(
                'Tokens need their own table. Add "rest_framework.authtoken", to INSTALLED_APPS in '
                "studio/settings.py, then run: uv run python manage.py migrate"
            )

    def test_01_permission_class(self):
        """IsOwnerOrReadOnly lets anyone read but only the owner change a board"""
        from rest_framework.permissions import BasePermission

        IsOwnerOrReadOnly = self.attr("pins.permissions", "IsOwnerOrReadOnly")
        self.assertTrue(
            isinstance(IsOwnerOrReadOnly, type) and issubclass(IsOwnerOrReadOnly, BasePermission),
            "pins/permissions.py: IsOwnerOrReadOnly should be a class that inherits from BasePermission.",
        )
        board = self.board(self.riya, "Lilac bedroom", is_public=True)
        check = IsOwnerOrReadOnly().has_object_permission
        cases = [
            ("GET", self.meera, True, "a stranger READING a board she can see"),
            ("PATCH", self.meera, False, "a stranger CHANGING the board"),
            ("DELETE", self.meera, False, "a stranger DELETING the board"),
            ("PATCH", self.riya, True, "the owner changing her own board"),
        ]
        for method, user, expected, what in cases:
            allowed = bool(check(SimpleNamespace(method=method, user=user), None, board))
            self.assertEqual(
                allowed,
                expected,
                f"has_object_permission returned {allowed} for {what}; it should be {expected}. Return True for "
                "SAFE_METHODS, otherwise return obj.owner == request.user.",
            )

    def test_02_public_boards_are_read_only_for_strangers(self):
        """A stranger can GET my public board but gets 403 for PATCH and DELETE"""
        board = self.board(self.riya, "Lilac bedroom", is_public=True)
        self.client.force_login(self.meera)
        response = self.call("get", f"{LIST}{board.pk}/")
        self.assert_status(response, 200, "GET someone else's PUBLIC board (return own + public boards in get_queryset)")
        for method in ("patch", "delete"):
            response = self.call(method, f"{LIST}{board.pk}/", {"name": "hacked"} if method == "patch" else None)
            self.assert_status(
                response, 403, f"{method.upper()} on someone else's public board (add IsOwnerOrReadOnly to permission_classes)"
            )
        board.refresh_from_db()
        self.assertEqual(board.name, "Lilac bedroom", "A stranger changed my board through the API.")

    def test_03_private_boards_stay_hidden(self):
        """The list has my boards and public boards, and private boards of others stay 404"""
        self.board(self.riya, "Lilac bedroom")
        self.board(self.meera, "Meera public garden", is_public=True)
        secret = self.board(self.meera, "Meera secret plans")
        self.client.force_login(self.riya)
        names = [b.get("name") for b in self.json_body(self.call("get", LIST))]
        for name in ("Lilac bedroom", "Meera public garden"):
            self.assertIn(name, names, f'"{name}" is missing from GET /api/pins/boards/. Show my boards plus every public board.')
        self.assertNotIn("Meera secret plans", names, "Someone else's private board is in my list.")
        response = self.call("get", f"{LIST}{secret.pk}/")
        self.assert_status(response, 404, "GET someone else's PRIVATE board (it must stay invisible)")

    def test_04_signed_out_is_401(self):
        """A caller with no login and no token gets 401"""
        response = self.call("get", LIST)
        self.assert_status(
            response,
            401,
            "GET /api/pins/boards/ with no login. Put TokenAuthentication first in authentication_classes, so DRF "
            'answers 401 "who are you?" instead of 403',
        )

    def test_05_get_a_token(self):
        """POST /api/pins/token/ with a correct username and password returns a token"""
        self.require_authtoken()
        get_user_model().objects.create_user(username="tara", password=PASSWORD)
        response = self.call("post", "/api/pins/token/", {"username": "tara", "password": PASSWORD})
        self.assert_status(response, 200, 'POST /api/pins/token/ (add path("token/", obtain_auth_token) to pins/api_urls.py)')
        self.assertIn("token", self.json_body(response), 'The answer should look like {"token": "..."}.')
        response = self.call("post", "/api/pins/token/", {"username": "tara", "password": "wrong-password"})
        self.assert_status(response, 400, "POST /api/pins/token/ with a wrong password")

    def test_06_token_works(self):
        """An Authorization: Token header logs you in to the API"""
        self.require_authtoken()
        Token = apps.get_model("authtoken", "Token")
        token = Token.objects.create(user=self.riya)
        self.board(self.riya, "Lilac bedroom")
        header = {"HTTP_AUTHORIZATION": f"Token {token.key}"}
        response = self.call("get", LIST, **header)
        self.assert_status(response, 200, "GET /api/pins/boards/ with a token (add TokenAuthentication to authentication_classes)")
        self.assertIn("Lilac bedroom", [b.get("name") for b in self.json_body(response)], "With Riya's token, her board should be listed.")
        response = self.call("post", LIST, {"name": "Made with a token"}, **header)
        self.assert_status(response, 201, "POST /api/pins/boards/ with a token")
        self.assertEqual(self.json_body(response).get("owner"), "riya", "A board created with Riya's token should belong to Riya.")
