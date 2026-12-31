"""Fake Google OAuth endpoints for the CMDB browser tests (test stacks only, never production).

Run:  python3 fake-google/server.py [port]   (default 9999)
Point the CMDB at it (compose override for the test stack):
  GOOGLE_CLIENT_ID=test-client  GOOGLE_CLIENT_SECRET=test-secret
  GOOGLE_AUTH_URL=http://127.0.0.1:9999/auth  GOOGLE_TOKEN_URL=http://127.0.0.1:9999/token
  GOOGLE_USERINFO_URL=http://127.0.0.1:9999/userinfo  GOOGLE_ALLOWED_DOMAINS=example.co.jp,example.com
GET /set?who=code-e2e chooses the Google account the next sign-in returns.
"""
import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

USERS = {
    # the temporary editor that global-setup.js creates has this address
    "code-e2e": {"sub": "g-e2e", "email": "e2e-google@example.co.jp", "email_verified": True, "hd": "example.co.jp", "name": "E2E"},
    "code-alice": {"sub": "g-alice", "email": "alice@example.co.jp", "email_verified": True, "hd": "example.co.jp", "name": "Alice"},
    "code-carol": {"sub": "g-carol", "email": "carol@example.com", "email_verified": True},
    "code-dave": {"sub": "g-dave", "email": "dave@other.org", "email_verified": True},
    "code-unverified": {"sub": "g-x", "email": "e2e-google@example.co.jp", "email_verified": False},
}
TOKENS = {}
NEXT = {"who": "code-e2e"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        sys.stderr.write("fake-google: " + (args[0] % args[1:]) + "\n")

    def _send(self, status, body=None, headers=()):
        self.send_response(status)
        for k, v in headers:
            self.send_header(k, v)
        if body is not None:
            self.send_header("Content-Type", "application/json")
        self.end_headers()
        if body is not None:
            self.wfile.write(json.dumps(body).encode())

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        if url.path == "/auth":
            loc = q["redirect_uri"] + "?" + urllib.parse.urlencode({"code": NEXT["who"], "state": q["state"]})
            return self._send(302, headers=[("Location", loc)])
        if url.path == "/set" and q.get("who") in USERS:
            NEXT["who"] = q["who"]
            return self._send(200, {"next": NEXT["who"]})
        if url.path == "/userinfo":
            info = TOKENS.get(self.headers.get("Authorization", "").replace("Bearer ", ""))
            return self._send(200 if info else 401, info or {"error": "invalid"})
        return self._send(404)

    def do_POST(self):
        body = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
        if body.get("client_secret") == "test-secret" and body.get("code") in USERS:
            TOKENS["tok-" + body["code"]] = USERS[body["code"]]
            return self._send(200, {"access_token": "tok-" + body["code"]})
        return self._send(400, {"error": "invalid_grant"})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9999
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
