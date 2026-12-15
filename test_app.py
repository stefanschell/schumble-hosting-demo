"""Tests for the Schumble Sites starter app."""

from __future__ import annotations

import http.client
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlencode

from app import create_server


class StarterAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tmp.name)
        self._start_server()

    def tearDown(self) -> None:
        self._stop_server()
        self.tmp.cleanup()

    def _start_server(self) -> None:
        self.server = create_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def _stop_server(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _request(
        self, method: str, path: str, form: dict[str, str] | None = None
    ) -> tuple[int, str, dict[str, str]]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            headers = {}
            body = None
            if form is not None:
                body = urlencode(form).encode("utf-8")
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            conn.request(method, path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read().decode("utf-8")
            return resp.status, data, {k.lower(): v for k, v in resp.getheaders()}
        finally:
            conn.close()

    def test_health_and_home_page(self) -> None:
        status, body, _ = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"status": "ok", "clicks": 0, "notes": 0})

        status, html_body, _ = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("Schumble Sites Starter", html_body)

    def test_counter_notes_escaping_and_persistence_across_restart(self) -> None:
        status, _, headers = self._request("POST", "/increment")
        self.assertEqual(status, 303)
        self.assertEqual(headers.get("location"), "/")

        status, _, _ = self._request("POST", "/notes", {"body": "<script>alert(1)</script> hello"})
        self.assertEqual(status, 303)

        # Restart the server against the same data directory to verify persistence.
        self._stop_server()
        self._start_server()

        status, body, _ = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"status": "ok", "clicks": 1, "notes": 1})

        status, html_body, _ = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertNotIn("<script>alert(1)</script>", html_body)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; hello", html_body)

        # Delete the note and confirm count returns to zero.
        status, _, _ = self._request("POST", "/notes/delete", {"id": "1"})
        self.assertEqual(status, 303)
        _, body, _ = self._request("GET", "/health")
        self.assertEqual(json.loads(body)["notes"], 0)

    def test_custom_app_title_from_env(self) -> None:
        old = os.environ.get("APP_TITLE")
        os.environ["APP_TITLE"] = "My Custom <Site>"
        try:
            status, html_body, _ = self._request("GET", "/")
            self.assertEqual(status, 200)
            self.assertIn("My Custom &lt;Site&gt;", html_body)
            self.assertIn("from APP_TITLE env var", html_body)
        finally:
            if old is None:
                os.environ.pop("APP_TITLE", None)
            else:
                os.environ["APP_TITLE"] = old


if __name__ == "__main__":
    unittest.main()
