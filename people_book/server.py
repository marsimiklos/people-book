"""People Book backend: static page plus a small per-user JSON API."""
import json
import os
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

DB = os.environ.get("DB_PATH", "/data/people.db")
PORT = int(os.environ.get("PORT", "8099"))
# Only the Supervisor may connect: it sets the X-Remote-User-* headers we trust.
ALLOW_FROM = os.environ.get("ALLOW_FROM", "172.30.32.2")
MAX_BODY = 10 * 1024 * 1024
PAGE = Path(__file__).with_name("index.html")


class BadRequest(Exception):
    pass


def init_db():
    with closing(sqlite3.connect(DB)) as con, con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS people ("
            "user_id TEXT NOT NULL, id TEXT NOT NULL, data TEXT NOT NULL,"
            "PRIMARY KEY (user_id, id))"
        )


def check_person(p):
    if not isinstance(p, dict):
        raise BadRequest("person must be an object")
    for key in ("id", "name"):
        if not isinstance(p.get(key), str) or not p[key]:
            raise BadRequest(f"{key} is required")
    for key, value in p.items():
        if key == "archived":
            ok = isinstance(value, bool)
        elif key == "history":
            ok = isinstance(value, list) and all(
                isinstance(h, dict)
                and all(isinstance(h.get(k), str) for k in ("gift", "date", "how"))
                for h in value
            )
        else:
            ok = isinstance(value, str)
        if not ok:
            raise BadRequest(f"invalid {key}")
    return p


class Handler(BaseHTTPRequestHandler):
    timeout = 60

    def send(self, status, body=b"", ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        try:
            size = int(self.headers.get("Content-Length", ""))
            if not 0 <= size <= MAX_BODY:
                raise ValueError
            return json.loads(self.rfile.read(size))
        except ValueError:
            raise BadRequest("invalid body") from None

    def handle_request(self):
        if self.client_address[0] != ALLOW_FROM:
            return self.send(403, {"error": "forbidden"})
        user = self.headers.get("X-Remote-User-Id", "").strip()
        if not user:
            return self.send(403, {"error": "unknown user"})
        path = urlsplit(self.path).path
        try:
            if self.command == "GET" and path == "/":
                return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if path == "/api/people":
                if self.command == "GET":
                    return self.list_people(user)
                if self.command == "PUT":
                    people = self.body()
                    if not isinstance(people, list):
                        raise BadRequest("expected a list")
                    return self.save(user, people)
            if path.startswith("/api/people/"):
                pid = unquote(path.removeprefix("/api/people/"))
                if self.command == "PUT":
                    person = self.body()
                    if not isinstance(person, dict):
                        raise BadRequest("person must be an object")
                    return self.save(user, [{**person, "id": pid}])
                if self.command == "DELETE":
                    return self.delete(user, pid)
            self.send(404, {"error": "not found"})
        except BadRequest as e:
            self.send(400, {"error": str(e)})
        except sqlite3.Error as e:
            self.log_error("database error: %s", e)
            self.send(500, {"error": "database error"})

    do_GET = do_PUT = do_DELETE = handle_request

    def list_people(self, user):
        with closing(sqlite3.connect(DB)) as con:
            rows = con.execute("SELECT data FROM people WHERE user_id = ?", (user,)).fetchall()
        self.send(200, [json.loads(r[0]) for r in rows])

    def save(self, user, people):
        """Insert or replace all given people in one transaction."""
        rows = [(user, check_person(p)["id"], json.dumps(p, ensure_ascii=False)) for p in people]
        with closing(sqlite3.connect(DB)) as con, con:
            con.executemany("INSERT OR REPLACE INTO people VALUES (?, ?, ?)", rows)
        self.send(200, {"ok": True})

    def delete(self, user, pid):
        with closing(sqlite3.connect(DB)) as con, con:
            con.execute("DELETE FROM people WHERE user_id = ? AND id = ?", (user, pid))
        self.send(200, {"ok": True})


if __name__ == "__main__":
    init_db()
    print(f"People Book listening on port {PORT}")
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
