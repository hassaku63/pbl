# coding: utf-8
"""
Tests for the project, user and team icons, the administrators and teams of a project, and its disk usage.
"""

import json
import unittest

from backlog.base import BacklogAPI, BacklogAPIError, BacklogError
from tests import fake_http

API_ENDPOINT = "https://{space}.backlog.jp/api/v2/{uri}"


class TestIcons(unittest.TestCase):
    def setUp(self):
        self.space = "space"
        self.api = BacklogAPI(self.space, "api_key")

    @fake_http.activate
    def test_icons(self):
        cases = [
            ("project", lambda: self.api.project.get_image("TEST"), "projects/TEST/image", "logo_mark.png"),
            ("user", lambda: self.api.user.get_icon(12), "users/12/icon", "person_168.gif"),
            ("team", lambda: self.api.team.get_icon(3), "teams/3/icon", "team_168.gif"),
        ]
        for name, call, uri, filename in cases:
            with self.subTest(name):
                fake_http.add(fake_http.GET, API_ENDPOINT.format(space=self.space, uri=uri), body=b"GIF89a",
                              content_type="application/octet-stream",
                              headers={"Content-Disposition": 'attachment;filename="{}"'.format(filename)})

                self.assertEqual({"name": filename, "data": b"GIF89a"}, call())
                self.assertEqual("/api/v2/" + uri, fake_http.last_request().path.split("?")[0])


class TestUserIconRedirect(unittest.TestCase):
    """
    The API redirects user icons to the Nulab account service. The redirect is followed without credentials.
    """

    ICON = "https://space.backlog.jp/api/v2/users/12/icon"
    PHOTO = "https://apps.example.com/account/abc/photo/large"

    def _assert_no_credentials(self, req):
        self.assertEqual("apps.example.com", req.host)
        self.assertIsNone(req.headers.get("Backlog-API-Key"))
        self.assertIsNone(req.headers.get("Authorization"))

    @fake_http.activate
    def test_follows_the_redirect_without_credentials(self):
        for name, api in [("API key", BacklogAPI("space", "api_key")), ("OAuth", BacklogAPI("space", access_token="token"))]:
            with self.subTest(name):
                fake_http.add(fake_http.GET, self.ICON, status=303, headers={"Location": self.PHOTO})
                fake_http.add(fake_http.GET, self.PHOTO, body=b"\x89PNG", content_type="image/png")

                self.assertEqual({"name": None, "data": b"\x89PNG"}, api.user.get_icon(12))

                icon_request, photo_request = fake_http.calls[-2:]
                self.assertEqual("space.backlog.jp", icon_request.host)
                self._assert_no_credentials(photo_request)
                self.assertEqual("/account/abc/photo/large", photo_request.path)

    @fake_http.activate
    def test_follows_relative_and_chained_redirects(self):
        api = BacklogAPI("space", "api_key")
        fake_http.add(fake_http.GET, self.ICON, status=303, headers={"Location": self.PHOTO})
        fake_http.add(fake_http.GET, self.PHOTO, status=302, headers={"Location": "/cdn/photo.png"})
        fake_http.add(fake_http.GET, "https://apps.example.com/cdn/photo.png", body=b"GIF89a",
                      headers={"Content-Disposition": 'attachment;filename="photo.png"'})

        self.assertEqual({"name": "photo.png", "data": b"GIF89a"}, api.user.get_icon(12))
        self._assert_no_credentials(fake_http.last_request())

    @fake_http.activate
    def test_refuses_non_https_redirects(self):
        api = BacklogAPI("space", "api_key")
        fake_http.add(fake_http.GET, self.ICON, status=303, headers={"Location": "http://apps.example.com/photo"})

        with self.assertRaises(BacklogError):
            api.user.get_icon(12)
        self.assertEqual(1, len(fake_http.calls))

    @fake_http.activate
    def test_stops_after_too_many_redirects(self):
        api = BacklogAPI("space", "api_key")
        fake_http.add(fake_http.GET, self.ICON, status=303, headers={"Location": self.PHOTO})
        fake_http.add(fake_http.GET, self.PHOTO, status=302, headers={"Location": self.PHOTO})

        with self.assertRaisesRegex(BacklogError, "Too many redirects"):
            api.user.get_icon(12)

    @fake_http.activate
    def test_redirect_without_location_raises(self):
        api = BacklogAPI("space", "api_key")
        fake_http.add(fake_http.GET, self.ICON, status=303)

        with self.assertRaises(BacklogAPIError) as cm:
            api.user.get_icon(12)
        self.assertEqual(303, cm.exception.status_code)

    @fake_http.activate
    def test_errors_of_the_redirected_request(self):
        api = BacklogAPI("space", "api_key")
        fake_http.add(fake_http.GET, self.ICON, status=303, headers={"Location": self.PHOTO})
        fake_http.add(fake_http.GET, self.PHOTO, status=404, body="not found")

        with self.assertRaises(BacklogAPIError) as cm:
            api.user.get_icon(12)
        self.assertEqual(404, cm.exception.status_code)


class TestProjectMembers(unittest.TestCase):
    def setUp(self):
        self.space = "space"
        self.api = BacklogAPI(self.space, "api_key")

    @fake_http.activate
    def test_requests(self):
        p = self.api.project
        cases = [
            ("list_administrators", lambda: p.list_administrators("TEST"), "projects/TEST/administrators"),
            ("list_teams", lambda: p.list_teams(1), "projects/1/teams"),
            ("get_disk_usage", lambda: p.get_disk_usage("TEST"), "projects/TEST/diskUsage"),
        ]
        for name, call, uri in cases:
            with self.subTest(name):
                fake_http.add(fake_http.GET, API_ENDPOINT.format(space=self.space, uri=uri), body=json.dumps([{"called": name}]))

                self.assertEqual([{"called": name}], call())

                req = fake_http.last_request()
                self.assertEqual("GET", req.method)
                self.assertEqual("/api/v2/" + uri, req.path.split("?")[0])


if __name__ == "__main__":
    unittest.main()
