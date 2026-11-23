import json
import unittest
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vast.server import Table


class TableTests(unittest.TestCase):
    def setUp(self):
        self.table = Table(0)
        self.thread = Thread(target=self.table.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.table.server_port}"

    def tearDown(self):
        self.table.shutdown()
        self.table.server_close()
        self.thread.join()

    def request(self, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        req = Request(self.url + path, data=data, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=3) as response:
            return json.load(response)

    def test_stale_retry_and_invalid_action_preserve_revision(self):
        start = self.request("/api/table")
        action = {"revision": start["revision"], "action": {"type": "crusade", "value": "W"}}
        after = self.request("/api/action", action)
        with self.assertRaises(HTTPError) as stale:
            self.request("/api/action", action)
        self.assertEqual(stale.exception.code, 409)
        with self.assertRaises(HTTPError) as invalid:
            self.request(
                "/api/action", {"revision": after["revision"], "action": {"type": "attack"}}
            )
        self.assertEqual(invalid.exception.code, 400)
        self.assertEqual(after, self.request("/api/table"))
        reset = self.request("/api/reset", {"revision": after["revision"]})
        self.assertEqual(reset["phase"], "approach")
        self.assertEqual(reset["revision"], 2)
