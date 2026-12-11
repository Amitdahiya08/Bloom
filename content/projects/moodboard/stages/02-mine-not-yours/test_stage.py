"""Stage 2: Mine, not yours. Boards belong to a user; strangers get 404 (private) or 403 (public, read-only)."""
from bloom_test import BloomTestCase
from django.contrib.auth import get_user_model

IMAGE = "https://example.com/peony.jpg"


class MineNotYoursTests(BloomTestCase):
    def setUp(self):
        User = get_user_model()
        self.riya = User.objects.create(username="riya")
        self.meera = User.objects.create(username="meera")
        self.client.force_login(self.riya)  # every test runs as Riya

    def board(self, owner, name: str, is_public: bool = False):
        Board = self.model("pins", "Board")
        return Board.objects.create(owner=owner, name=name, is_public=is_public)

    def get(self, path: str):
        self.require_path(path)
        return self.client.get(path)

    def test_01_models(self):
        """Board and Pin models exist with the fields from the brief"""
        Board = self.model("pins", "Board")
        Pin = self.model("pins", "Pin")
        self.require_fields(Board, "owner", "name", "is_public", "created_at")
        self.require_fields(Pin, "board", "title", "image_url", "note", "created_at")
        self.assertTrue(
            hasattr(self.riya, "boards") and "pins" in self.field_names(Board),
            'Give the ForeignKeys a related_name: Board.owner uses related_name="boards" and Pin.board uses '
            'related_name="pins", so user.boards and board.pins work.',
        )

    def test_02_home_lists_only_my_boards(self):
        """The home page lists my boards and never someone else's"""
        self.board(self.riya, "Pastel kitchen")
        self.board(self.meera, "Meera secret plans")
        self.board(self.meera, "Meera public garden", is_public=True)
        response = self.get("/pins/")
        self.assert_status(response, 200, "/pins/")
        self.assert_contains_text(response, "Pastel kitchen", "the home page (list request.user.boards.all())")
        body = response.content.decode()
        if "Meera" in body:
            self.fail(
                "The home page shows Meera's boards to Riya. List only the boards of the logged-in user: "
                "request.user.boards.all() (or Board.objects.filter(owner=request.user))."
            )

    def test_03_create_board_owned_by_me(self):
        """Creating a board at /pins/boards/new/ makes the logged-in user its owner"""
        path = self.url("pins:board-create")
        self.assertEqual(path, "/pins/boards/new/", f'"pins:board-create" should be /pins/boards/new/, not {path}.')
        self.assert_status(self.get(path), 200, "GET /pins/boards/new/")
        response = self.client.post(path, {"name": "Cozy corners", "is_public": "on", "owner": self.meera.pk})
        Board = self.model("pins", "Board")
        board = Board.objects.filter(name="Cozy corners").first()
        if board is None:
            self.fail("Posting a name to /pins/boards/new/ did not create a board. Check form.is_valid() and save().")
        self.assertEqual(
            board.owner,
            self.riya,
            "The new board's owner is not the logged-in user. Leave owner out of the form's fields and set it "
            "yourself: board = form.save(commit=False), board.owner = request.user, board.save().",
        )
        self.assertTrue(board.is_public, "The board should be public when the is_public box is ticked.")
        self.assert_status(response, 302, "a successful board create (redirect after POST)")

    def test_04_my_board_detail(self):
        """My board's page at /pins/boards/<id>/ shows its name and its pins"""
        board = self.board(self.riya, "Pastel kitchen")
        board.pins.create(title="Mint tiles", image_url=IMAGE)
        path = self.url("pins:board-detail", board.pk)
        self.assertEqual(path, f"/pins/boards/{board.pk}/", f'"pins:board-detail" should be /pins/boards/<id>/, not {path}.')
        response = self.get(path)
        self.assert_status(response, 200, "my own board's page")
        self.assert_contains_text(response, "Pastel kitchen", "the board page")
        self.assert_contains_text(response, "Mint tiles", "the board page (loop over board.pins.all)")

    def test_05_someone_elses_board(self):
        """Someone else's board: private answers 404, public can be viewed"""
        private = self.board(self.meera, "Meera secret plans")
        response = self.get(f"/pins/boards/{private.pk}/")
        if response.status_code == 200:
            self.fail(
                "Riya can open Meera's private board. Look the board up only among boards she may see: "
                "her own, or public ones (Q(owner=request.user) | Q(is_public=True)), with get_object_or_404."
            )
        self.assert_status(response, 404, "someone else's private board")
        public = self.board(self.meera, "Meera public garden", is_public=True)
        response = self.get(f"/pins/boards/{public.pk}/")
        self.assert_status(response, 200, "someone else's public board (public boards are for everyone to look at)")
        self.assert_contains_text(response, "Meera public garden", "the public board's page")

    def test_06_add_pin_to_my_board(self):
        """Adding a pin at /pins/boards/<id>/pins/new/ puts it on my board"""
        board = self.board(self.riya, "Pastel kitchen")
        path = self.url("pins:pin-create", board.pk)
        self.assertEqual(path, f"/pins/boards/{board.pk}/pins/new/", f'"pins:pin-create" should be /pins/boards/<id>/pins/new/, not {path}.')
        self.assert_status(self.get(path), 200, "GET the add-a-pin page of my board")
        response = self.client.post(path, {"title": "Peach mugs", "image_url": IMAGE, "note": "for the shelf"})
        self.assertTrue(
            board.pins.filter(title="Peach mugs").exists(),
            "Posting a pin to my own board did not save it on that board. Use form.save(commit=False), set "
            "pin.board = board, then pin.save().",
        )
        self.assert_status(response, 302, "a successful pin create (redirect after POST)")

    def test_07_strangers_cannot_add_pins(self):
        """Adding a pin to someone else's board: 403 if it is public, 404 if it is private"""
        public = self.board(self.meera, "Meera public garden", is_public=True)
        private = self.board(self.meera, "Meera secret plans")
        pin = {"title": "Sneaky pin", "image_url": IMAGE}
        response = self.client.post(f"/pins/boards/{public.pk}/pins/new/", pin)
        self.assertFalse(public.pins.exists(), "Riya added a pin to Meera's board. Only the owner may add pins.")
        self.assert_status(
            response, 403, "adding a pin to someone else's PUBLIC board (she can see it, so say 403: raise PermissionDenied)"
        )
        response = self.client.post(f"/pins/boards/{private.pk}/pins/new/", pin)
        self.assertFalse(private.pins.exists(), "Riya added a pin to Meera's private board. Only the owner may add pins.")
        self.assert_status(response, 404, "adding a pin to someone else's PRIVATE board (she must not learn it exists)")

    def test_08_board_pages_need_login(self):
        """Signed-out visitors are sent to the login page from board pages"""
        board = self.board(self.riya, "Pastel kitchen")
        self.client.logout()
        for path in ("/pins/boards/new/", f"/pins/boards/{board.pk}/", f"/pins/boards/{board.pk}/pins/new/"):
            response = self.get(path)
            self.assert_status(response, 302, f"{path} when signed out (add @login_required)")
