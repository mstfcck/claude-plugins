"""JSON over HTTP: POST /signup, POST /login, GET /notes?user=<id>, POST /notes."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from app import auth, db

CONN = db.connect("notes.db")


class Handler(BaseHTTPRequestHandler):
    def _json(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length) or b"{}")

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._body()
        if path == "/signup":
            try:
                auth.signup(CONN, body["email"], body["password"])
            except ValueError as err:
                return self._json(409, {"error": str(err)})
            return self._json(201, {"ok": True})
        if path == "/login":
            user = auth.login(CONN, body["email"], body["password"])
            return self._json(200 if user else 401, {"user": user["id"]} if user else {"error": "bad login"})
        if path == "/notes":
            db.add_note(CONN, body["user"], body["body"])
            return self._json(201, {"ok": True})
        return self._json(404, {"error": "not found"})

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/notes":
            user = int(parse_qs(url.query)["user"][0])
            return self._json(200, {"notes": db.notes_for(CONN, user)})
        return self._json(404, {"error": "not found"})


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
