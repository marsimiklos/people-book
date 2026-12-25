"""Run with: python -m unittest test_server.py"""
import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

import server


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        server.DB = os.path.join(self.tmp.name, "t.db")
        server.ALLOW_FROM = "127.0.0.1"
        server.Handler.log_message = lambda *a: None
        server.init_db()
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, method, path, user="anna", body=None):
        con = HTTPConnection("127.0.0.1", self.srv.server_port, timeout=5)
        headers = {"X-Remote-User-Id": user} if user else {}
        con.request(method, path, None if body is None else json.dumps(body), headers)
        r = con.getresponse()
        data = r.read()
        con.close()
        return r.status, json.loads(data) if path != "/" else data

    def people(self, user):
        return self.call("GET", "/api/people", user)[1]

    def test_users_are_isolated(self):
        self.call("PUT", "/api/people/p1", "anna", {"name": "Éva"})
        self.assertEqual(self.people("bela"), [])
        self.call("PUT", "/api/people/p1", "bela", {"name": "Other"})
        self.call("DELETE", "/api/people/p1", "bela")
        self.assertEqual(self.people("anna"), [{"name": "Éva", "id": "p1"}])

    def test_unknown_user_and_address_are_rejected(self):
        self.assertEqual(self.call("GET", "/api/people", None)[0], 403)
        self.assertEqual(self.call("GET", "/", None)[0], 403)
        server.ALLOW_FROM = "172.30.32.2"
        self.assertEqual(self.call("GET", "/api/people")[0], 403)

    def test_import_merges_and_is_atomic(self):
        self.call("PUT", "/api/people/p1", body={"name": "Old"})
        self.call("PUT", "/api/people/p2", body={"name": "Kept"})
        bad = [{"id": "p1", "name": "New"}, {"id": "p3", "name": ""}]
        self.assertEqual(self.call("PUT", "/api/people", body=bad)[0], 400)
        self.assertEqual({p["name"] for p in self.people("anna")}, {"Old", "Kept"})
        self.assertEqual(self.call("PUT", "/api/people", body=bad[:1])[0], 200)
        self.assertEqual({p["name"] for p in self.people("anna")}, {"New", "Kept"})

    def test_invalid_input(self):
        for body in ({"name": ""}, {"name": "A", "phone": 5}, {"name": "A", "history": [{}]}, []):
            self.assertEqual(self.call("PUT", "/api/people/p1", body=body)[0], 400)


if __name__ == "__main__":
    unittest.main()
