"""Stage 1: Hello, Django. The diary app is switched on and answers at /diary/."""
from bloom_test import BloomTestCase


class HelloDjangoTests(BloomTestCase):
    def test_01_app_is_switched_on(self):
        """The diary app is in INSTALLED_APPS"""
        self.require_app("diary")

    def test_02_url_name_points_to_diary(self):
        """The URL named diary:home is /diary/"""
        path = self.url("diary:home")
        self.assertEqual(
            path,
            "/diary/",
            f'The URL named "diary:home" is {path}, but it should be /diary/. In studio/urls.py, '
            f'check the line path("diary/", include("diary.urls")), and in diary/urls.py check '
            f'that the home path is the empty string "".',
        )

    def test_03_page_loads(self):
        """Opening /diary/ gives a page (status 200)"""
        self.require_path("/diary/")
        response = self.client.get("/diary/")
        self.assert_status(response, 200, "/diary/")

    def test_04_page_says_petal_diary(self):
        """The page at /diary/ shows the words Petal Diary"""
        self.require_path("/diary/")
        response = self.client.get("/diary/")
        self.assert_status(response, 200, "/diary/")
        self.assert_contains_text(response, "Petal Diary", "the page at /diary/")
