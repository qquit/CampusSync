import json
import os
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from campussync.server import Handler


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, body=None, headers=None):
        conn = HTTPConnection("127.0.0.1", self.server.server_port)
        conn.request(method, path, body, headers or {})
        response = conn.getresponse()
        result = response.status, response.read(), dict(response.getheaders())
        conn.close()
        return result

    def test_demo(self):
        with patch.dict(os.environ, {"CANVAS_ICS_URL": ""}):
            status, data, headers = self.request("GET", "/api/events")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)["mode"], "demo")
        self.assertEqual(headers["Cache-Control"], "no-store")

    def test_configured_feed(self):
        ics = "BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20270110\nSUMMARY:Quiz\nEND:VEVENT\nEND:VCALENDAR"
        with patch.dict(os.environ, {"CANVAS_ICS_URL": "https://example.com/private"}):
            with patch("campussync.server.read_feed", return_value=ics):
                status, data, _ = self.request("GET", "/api/events")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)["events"][0]["title"], "Quiz")
        self.assertNotIn(b"private", data)

    def test_failed_feed_hides_url(self):
        with patch.dict(os.environ, {"CANVAS_ICS_URL": "https://example.com/secret"}):
            with patch("campussync.server.read_feed", side_effect=Exception("secret")):
                status, data, _ = self.request("GET", "/api/events")
        self.assertEqual(status, 502)
        self.assertNotIn(b"secret", data)

    def test_import(self):
        ics = "BEGIN:VCALENDAR\nEND:VCALENDAR"
        status, data, _ = self.request("POST", "/api/import", ics, {"Content-Type": "application/octet-stream"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)["mode"], "import")

    def test_reject_foreign_host_and_origin(self):
        self.assertEqual(self.request("GET", "/api/events", headers={"Host": "evil.invalid"})[0], 403)
        self.assertEqual(self.request("POST", "/api/import", "x", {"Origin": "https://evil.invalid"})[0], 403)

    def test_static(self):
        status, data, headers = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"CampusSync", data)
        self.assertIn("Content-Security-Policy", headers)

    def test_reject_bad_import(self):
        self.assertEqual(self.request("POST", "/api/import", "invalid", {"Content-Type": "application/octet-stream"})[0], 400)
