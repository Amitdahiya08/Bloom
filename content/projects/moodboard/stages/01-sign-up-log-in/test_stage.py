"""Stage 1: Sign up, log in, log out. Moodboard's home page is for signed-in people only."""
from bloom_test import BloomTestCase
from django.contrib.auth import get_user_model

PASSWORD = "petal-pass-2026"


class SignUpLogInTests(BloomTestCase):
    def make_user(self, username: str = "riya"):
        return get_user_model().objects.create_user(username=username, password=PASSWORD)

    def test_01_app_and_home_url(self):
        """The pins app is switched on and its home page is at /pins/"""
        self.require_app("pins")
        path = self.url("pins:home")
        self.assertEqual(
            path,
            "/pins/",
            f'The URL named "pins:home" is {path}, but it should be /pins/. In studio/urls.py include '
            'pins.urls under "pins/", and in pins/urls.py use path("", ..., name="home").',
        )

    def test_02_home_needs_login(self):
        """A signed-out visitor who opens /pins/ is sent to the login page"""
        self.require_path("/pins/")
        response = self.client.get("/pins/")
        if response.status_code == 200:
            self.fail(
                "A signed-out visitor can see /pins/. Put @login_required (from "
                "django.contrib.auth.decorators) on the line above your home view."
            )
        self.assert_status(response, 302, "/pins/ when signed out")
        where = response.headers.get("Location", "")
        self.assertTrue(
            where.startswith("/accounts/login/") and "next=/pins/" in where,
            f"Signed-out visitors should go to /accounts/login/?next=/pins/, but they were sent to {where}. "
            'Check that studio/urls.py has path("accounts/", include("django.contrib.auth.urls")).',
        )

    def test_03_login_page(self):
        """The login page loads at /accounts/login/"""
        self.require_path("/accounts/login/")
        try:
            response = self.client.get("/accounts/login/")
        except Exception as exc:  # TemplateDoesNotExist and friends
            self.fail(
                f"The login page crashed ({type(exc).__name__}: {exc}). Django's login view looks for the "
                "template registration/login.html: create templates/registration/login.html in your studio "
                "folder (next to base.html)."
            )
        self.assert_status(response, 200, "/accounts/login/")
        self.assert_contains_text(response, 'name="password"', "the login page (show the form with {{ form.as_p }})")

    def test_04_signup_creates_user(self):
        """Signing up at /pins/signup/ creates an account with a hashed password and logs you in"""
        self.require_path("/pins/signup/")
        try:
            page = self.client.get("/pins/signup/")
        except Exception as exc:
            self.fail(f"The sign-up page crashed ({type(exc).__name__}: {exc}). Check pins/templates/pins/signup.html exists.")
        self.assert_status(page, 200, "GET /pins/signup/")
        self.assert_contains_text(page, 'name="password2"', "the sign-up page (use UserCreationForm and {{ form.as_p }})")
        response = self.client.post(
            "/pins/signup/", {"username": "meera", "password1": PASSWORD, "password2": PASSWORD}
        )
        user = get_user_model().objects.filter(username="meera").first()
        if user is None:
            self.fail(
                "Posting a username and two matching passwords to /pins/signup/ did not create a user. "
                "In the POST branch, check form.is_valid() and then call form.save()."
            )
        self.assertNotEqual(
            user.password,
            PASSWORD,
            "The password was stored as plain text. Never set user.password yourself: UserCreationForm's "
            "save() (or user.set_password) stores a hash instead.",
        )
        self.assertTrue(user.check_password(PASSWORD), "The new user cannot log in with the password she chose.")
        self.assert_status(response, 302, "a successful sign-up (redirect to the home page)")
        self.assertEqual(
            response.headers.get("Location"),
            "/pins/",
            'After signing up, redirect to the home page with redirect("pins:home").',
        )
        home = self.client.get("/pins/")
        self.assert_status(home, 200, "/pins/ right after signing up (call login(request, user) after form.save())")

    def test_05_signup_rejects_mismatched_passwords(self):
        """A sign-up with two different passwords shows the form again and creates nobody"""
        response = self.client.post(
            "/pins/signup/", {"username": "meera", "password1": PASSWORD, "password2": "something-else-1"}
        )
        self.assert_status(response, 200, "a sign-up with mismatched passwords (show the form again)")
        self.assertFalse(
            get_user_model().objects.filter(username="meera").exists(),
            "A user was created even though the two passwords did not match. Only save when form.is_valid().",
        )

    def test_06_login_greets_by_name(self):
        """Logging in sends you to /pins/, which greets you by your username"""
        self.make_user("riya")
        response = self.client.post("/accounts/login/", {"username": "riya", "password": PASSWORD})
        self.assert_status(response, 302, "a correct login (Django redirects after logging in)")
        self.assertEqual(
            response.headers.get("Location"),
            "/pins/",
            'After logging in you should land on /pins/. In studio/settings.py set LOGIN_REDIRECT_URL = "pins:home".',
        )
        home = self.client.get("/pins/")
        self.assert_status(home, 200, "/pins/ when signed in")
        self.assert_contains_text(home, "riya", "the home page (show {{ user.username }})")

    def test_07_logout(self):
        """Logging out (a POST to /accounts/logout/) ends the session"""
        self.make_user("riya")
        self.client.post("/accounts/login/", {"username": "riya", "password": PASSWORD})
        response = self.client.post("/accounts/logout/")
        self.assertIn(
            response.status_code,
            (200, 302),
            f"POST /accounts/logout/ answered {response.status_code}. Check the accounts/ include in studio/urls.py.",
        )
        after = self.client.get("/pins/")
        self.assert_status(after, 302, "/pins/ after logging out (you should be sent to the login page again)")
