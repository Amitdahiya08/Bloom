"""Stage 3: Django REST Framework. The boards API at /api/pins/boards/ is a ModelViewSet behind a router."""
from bloom_test import BloomTestCase
from django.contrib.auth import get_user_model
from django.urls import Resolver404, resolve

LIST = "/api/pins/boards/"
IMAGE = "https://example.com/peony.jpg"


class DjangoRestFrameworkTests(BloomTestCase):
    def setUp(self):
        User = get_user_model()
        self.riya = User.objects.create(username="riya")
        self.meera = User.objects.create(username="meera")
        self.client.force_login(self.riya)

    def board(self, owner, name: str, is_public: bool = False):
        return self.model("pins", "Board").objects.create(owner=owner, name=name, is_public=is_public)

    def call(self, method: str, path: str, data=None):
        self.require_path(path)
        return getattr(self.client, method)(path, data=data, content_type="application/json")

    def test_01_serializer_and_viewset(self):
        """BoardSerializer is a ModelSerializer and /api/pins/boards/ is served by a ModelViewSet"""
        from rest_framework import serializers, viewsets

        BoardSerializer = self.attr("pins.serializers", "BoardSerializer")
        self.assertTrue(
            isinstance(BoardSerializer, type) and issubclass(BoardSerializer, serializers.ModelSerializer),
            "pins/serializers.py: BoardSerializer should be a class that inherits from serializers.ModelSerializer.",
        )
        try:
            match = resolve(LIST)
        except Resolver404:
            self.fail(
                'Nothing answers at /api/pins/boards/. In studio/urls.py add path("api/pins/", include("pins.api_urls")), '
                'and in pins/api_urls.py register your viewset: router.register("boards", BoardViewSet, basename="board").'
            )
        view_class = getattr(match.func, "cls", None)
        self.assertTrue(
            view_class is not None and issubclass(view_class, viewsets.ModelViewSet),
            "/api/pins/boards/ should come from a router and a class that inherits from viewsets.ModelViewSet.",
        )

    def test_02_signed_out_is_refused(self):
        """Signed-out callers cannot use the boards API"""
        self.client.logout()
        response = self.call("get", LIST)
        self.assertIn(
            response.status_code,
            (401, 403),
            f"A signed-out caller got {response.status_code} from GET /api/pins/boards/. Add "
            "permission_classes = [IsAuthenticated] to your viewset.",
        )

    def test_03_create_board(self):
        """POST /api/pins/boards/ creates a board owned by the logged-in user and answers 201"""
        response = self.call("post", LIST, {"name": "Lilac bedroom", "is_public": True, "owner": "meera"})
        self.assert_status(response, 201, "POST /api/pins/boards/")
        data = self.json_body(response)
        missing = [k for k in ("id", "name", "is_public", "owner", "pins", "created_at") if k not in data]
        self.assertFalse(
            missing,
            f"The new board's JSON is missing: {', '.join(missing)}. BoardSerializer's fields should be "
            '["id", "name", "is_public", "owner", "pins", "created_at"].',
        )
        self.assertEqual(
            data["owner"],
            "riya",
            f'"owner" should be the logged-in user\'s username ("riya"), but it is {data["owner"]!r}. Use '
            'serializers.ReadOnlyField(source="owner.username") and set the owner in perform_create.',
        )
        board = self.model("pins", "Board").objects.get(pk=data["id"])
        self.assertEqual(board.owner, self.riya, "The board was saved with the wrong owner. Use serializer.save(owner=self.request.user).")

    def test_04_bad_data_is_400(self):
        """A board without a name is refused with 400 and the error for "name\""""
        response = self.call("post", LIST, {"name": ""})
        self.assert_status(response, 400, "POST /api/pins/boards/ with an empty name")
        self.assertIn("name", self.json_body(response), 'The 400 answer should say what is wrong with "name" (serializer.errors does this for you).')

    def test_05_list_shows_only_my_boards(self):
        """GET /api/pins/boards/ returns a list with my boards and not someone else's private ones"""
        self.board(self.riya, "Lilac bedroom")
        self.board(self.meera, "Meera secret plans")
        data = self.json_body(self.call("get", LIST))
        self.assertIsInstance(data, list, "GET /api/pins/boards/ should return a JSON list of boards.")
        names = [b.get("name") for b in data]
        self.assertIn("Lilac bedroom", names, "My own board is missing from the list.")
        self.assertNotIn(
            "Meera secret plans",
            names,
            "Someone else's private board is in my list. In get_queryset return only the logged-in user's boards.",
        )

    def test_06_detail_with_pins(self):
        """GET /api/pins/boards/<id>/ shows the board with its pins inside"""
        board = self.board(self.riya, "Lilac bedroom")
        board.pins.create(title="Lavender curtains", image_url=IMAGE)
        response = self.call("get", f"{LIST}{board.pk}/")
        self.assert_status(response, 200, "GET /api/pins/boards/<id>/ for my board")
        pins = self.json_body(response).get("pins")
        self.assertTrue(
            isinstance(pins, list) and pins and pins[0].get("title") == "Lavender curtains",
            'The board\'s "pins" should be a list of its pins. In BoardSerializer add pins = PinSerializer(many=True, read_only=True).',
        )

    def test_07_update_and_delete(self):
        """PATCH renames my board (200) and DELETE removes it (204)"""
        board = self.board(self.riya, "Lilac bedroom")
        response = self.call("patch", f"{LIST}{board.pk}/", {"name": "Lilac dreams"})
        self.assert_status(response, 200, "PATCH /api/pins/boards/<id>/")
        board.refresh_from_db()
        self.assertEqual(board.name, "Lilac dreams", "PATCH answered 200 but the board's name did not change.")
        response = self.call("delete", f"{LIST}{board.pk}/")
        self.assert_status(response, 204, "DELETE /api/pins/boards/<id>/")
        self.assertFalse(self.model("pins", "Board").objects.filter(pk=board.pk).exists(), "DELETE answered but the board still exists.")

    def test_08_someone_elses_private_board_is_404(self):
        """Someone else's private board answers 404 to GET, PATCH and DELETE"""
        board = self.board(self.meera, "Meera secret plans")
        for method in ("get", "patch", "delete"):
            response = self.call(method, f"{LIST}{board.pk}/", {"name": "hacked"} if method == "patch" else None)
            self.assert_status(response, 404, f"{method.upper()} on someone else's private board (filter get_queryset by owner)")
        board.refresh_from_db()
        self.assertEqual(board.name, "Meera secret plans", "Someone else's board was changed through the API.")
