"""The owner's dashboard: a local page over every project's `.docs/owner-task.md`.

    python dashboard/server.py [--open] [--port 8765] [--root DIR ...] [--data DIR]

Standard library only, bound to 127.0.0.1. `--open` opens the browser once it listens; when the port
already answers as this dashboard, it only opens the browser and exits 0. A port held by anything else
is reported (exit 2). `--root` (repeatable, tests) replaces the project list; `--data` replaces
~/.claude/asdev-dashboard/ (lock, click log, backups, config.json with {"roots": [...]}).

API CONTRACT (for the page in dashboard/static/)
================================================

Every request: the `Host` header must be exactly `127.0.0.1:<port>` or `localhost:<port>`, else 403.
Every response carries: Content-Security-Policy `default-src 'none'; script-src 'self'; style-src
'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors
'none'`, X-Content-Type-Options nosniff, Referrer-Policy no-referrer, X-Frame-Options DENY,
Cache-Control no-store. So: no inline <script>, no style="" attributes, no data: images.

Static files, a fixed list (anything else is 404; no path is ever built from the URL):
    GET /              static/index.html
    GET /app.js        static/app.js         (text/javascript)
    GET /app.css       static/app.css        (text/css)
    GET /favicon.svg   static/favicon.svg    (image/svg+xml; optional, 404 while absent)
The token: index.html must hold the literal placeholder `__DASHBOARD_TOKEN__` once, inside
`<meta name="dashboard-token" content="__DASHBOARD_TOKEN__">`. The server replaces it with a random
token made at each start. The page reads it from that meta tag and sends it on every /api/ request
as the header `X-Dashboard-Token`. A restarted server has a new token: a 403 with
`{"error": "...", "reload": true}` means reload the page (keep any half-typed comment).

    GET /health        no token; {"app": "owner-dashboard"} (how a second start finds the first)

All /api/ requests need the token. A POST also needs `Origin` exactly `http://<the Host header>`,
`Content-Type: application/json`, and a body under 16 kB. Errors answer
`{"ok": false, "error": "<a sentence for the owner>", "reload": <bool>}` with 400 (malformed),
403 (Host/Origin/token), 404, 409 (the item moved: reload is true, keep the typed comment),
413 (too big), 503 (busy: "try again", the click stays unsaved and can be retried) or 500 (unknown
whether it was written: reload is true).

GET /api/lists -> the model:
    {"read_at": "2026-12-12T14:02:05",
     "counts": {"waiting", "agent", "dropped", "ticked", "total", "later"},   (summed over projects)
     "reports": [Report],                       (clicks that no longer show; see below)
     "projects": [Project]}                     (in the configured order: setup repo first)
  Project, readable: {"id", "name", "path": "tilspire/.docs/owner-task.md", "ok": true, "error": "",
     "version": "<16 hex, changes with the bytes>", "title": "<the # heading>", "intro": [lines],
     "counts": {"waiting", "agent", "dropped", "ticked", "total", "later"},
     "sections": [Section], "items": [Item]}    (items: every item in file order; the same objects
                                                 as inside the groups)
  Project, unreadable (not UTF-8, over 1 MB, outside its root, missing):
     {"id", "name", "path", "ok": false, "error": "<why>"}   -> show "Can't read {path}: {error}."
  Section: {"title", "kind": "jobs"|"questions"|"screens"|"later"|"other", "skip": bool ("do not
     check" in the title), "intro": [lines before its first group or item: the "How to check" text],
     "counts": {...as above minus later}, "groups": [Group]}
  Group: {"release": "1.22.1"|null (the ### heading), "area": "Signed out"|null (the #### heading),
     "skip": bool (greyed, never counted), "intro": [lines under the heading before its first item;
     the plain bullets of a "Not ready yet (do not check)" area land here], "counts", "items": [Item]}
     A `###` heading with `####` areas under it yields one group per heading, in file order; groups
     with the same "release" belong to one release.
  Item: {"n": index in project.items, "line": 1-based line in the file,
     "state": "open" (waiting on the owner) | "agent" (the owner's `You` line is its last body line)
              | "dropped" (its last `You` line is "drop it.") | "ticked",
     "head": "<the checkbox line's own text>", "title": "<first paragraph, one line>", "body": [the rest, de-indented, raw markdown lines],
     "notes": [{"line": index into body, "date", "text", "drop": bool}]   (the owner's `You` lines,
              in order; other body lines after them are the agent's replies),
     "after": [raw lines after the item that belong to no item, e.g. a fence at column 0],
     "level": 0 top, 1 sub-item, ...; "parent": n|null,
     "counted": bool (false in "Before going commercial"/"Later" and in "do not check" groups),
     "readonly": "" | "<why>" (a checkbox inside a code block: show it, offer no buttons),
     "id": {"path": [headings], "words", "nth", "of"}}    (send it back unchanged)
  Lines are raw markdown text: put them in with textContent only (see the design's rich-text rules).
  Report: {"key", "project": id|null, "project_name", "time", "action", "words": the item's words,
     "text": the comment or null} -> "Put it back" / "Dismiss".

POST /api/act  {"project": id, "item": Item.id, "action": A, "text": "<comment>"|null}
    A: "tick" | "untick" | "comment" (needs text, 1..2000 chars, one line: every line break becomes a
       space; control characters and "<!--" are refused) | "drop" | "undrop" (removes the drop line
       while it is uncommitted, else adds "keep it, do not drop it.") | "uncomment" (takes back the
       last comment while the agent has not replied and it is uncommitted).
    -> {"ok": true, "project": Project}        (that project re-read after the write)
       plus "warning": "<a sentence>" when the list was written but something after it failed
       (the click log): the click IS saved, show the sentence. A comment or drop whose exact line
       is already the item's last body line (a retry after a lost answer) answers ok, writing nothing.
       503 means nothing was written; 500 (reload true) means it is unknown whether it was.
POST /api/report  {"key": Report.key, "action": "restore" | "dismiss"}
    restore -> {"ok": true, "project": Project}; dismiss -> {"ok": true}
"""
from __future__ import annotations

import argparse
import hmac
import json
import os
import secrets
import socket
import sys
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lists  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
}
PLACEHOLDER = b"__DASHBOARD_TOKEN__"
MAX_BODY = 16 * 1024
PORT = 8765
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                               "img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Cache-Control": "no-store",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "owner-dashboard"
    sys_version = ""

    def log_message(self, fmt, *args) -> None:  # quiet: the console window shows nothing per request
        pass

    # -- answers
    def send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        for k, v in HEADERS.items():
            self.send_header(k, v)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def json(self, status: int, data: dict) -> None:
        self.send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def refuse(self, status: int, error: str, reload: bool = False) -> None:
        self.json(status, {"ok": False, "error": error, "reload": reload})

    # -- the gates
    def host_ok(self) -> bool:
        port = self.server.server_address[1]
        return self.headers.get("Host", "") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def token_ok(self) -> bool:
        return hmac.compare_digest(self.headers.get("X-Dashboard-Token", "").encode("utf-8"),
                                   self.server.token.encode("utf-8"))

    def origin_ok(self) -> bool:
        return self.headers.get("Origin", "") == f"http://{self.headers.get('Host', '')}"

    # -- methods
    def do_GET(self) -> None:
        if not self.host_ok():
            return self.refuse(403, "wrong Host")
        route = self.path.split("?", 1)[0]
        if route == "/health":
            return self.json(200, {"app": "owner-dashboard"})
        if route.startswith("/api/"):
            if not self.token_ok():
                return self.refuse(403, "the page is out of date: reload it", True)
            if route == "/api/lists":
                return self.json(200, self.server.board.model())
            return self.refuse(404, "no such endpoint")
        hit = FILES.get(route)
        path = STATIC / hit[0] if hit else None
        if path is None or not path.is_file():
            return self.refuse(404, "not found")
        body = path.read_bytes()
        if route == "/":
            body = body.replace(PLACEHOLDER, self.server.token.encode("ascii"))
        self.send(200, body, hit[1])

    def do_POST(self) -> None:
        if not self.host_ok():
            return self.refuse(403, "wrong Host")
        if not self.origin_ok():
            return self.refuse(403, "wrong Origin")
        if not self.token_ok():
            return self.refuse(403, "the page is out of date: reload it", True)
        if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            return self.refuse(400, "send JSON")
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self.refuse(411, "Content-Length is required")
        if size < 0 or size >= MAX_BODY:
            return self.refuse(413, "the request is too big")
        try:
            data = json.loads(self.rfile.read(size).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.refuse(400, "malformed JSON")
        if not isinstance(data, dict):
            return self.refuse(400, "malformed request")
        route = self.path.split("?", 1)[0]
        board = self.server.board
        try:
            if route == "/api/act":
                return self.json(200, board.act(data.get("project"), data.get("item"), data.get("action"),
                                                data.get("text")))
            if route == "/api/report":
                return self.json(200, board.resolve_report(data.get("key"), data.get("action")))
        except lists.Refused as exc:
            return self.refuse(exc.status, str(exc), exc.reload)
        except OSError as exc:
            # act() answers every failure after its swap itself (a warning with ok): one that gets
            # here came before anything was written.
            return self.refuse(503, f"could not write: {exc}. Nothing changed: try again")
        except Exception as exc:  # noqa: BLE001 - whether the list changed is unknown: say so
            return self.refuse(500, f"something went wrong ({type(exc).__name__}): the list may or may not "
                                    "have changed, so the page re-reads it", True)
        return self.refuse(404, "no such endpoint")

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_PUT(self) -> None:
        self.refuse(405, "method not allowed")

    do_DELETE = do_PATCH = do_OPTIONS = do_PUT


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows SO_REUSEADDR lets a second program bind the same port; take it exclusively instead,
    # so a port already in use is reported rather than shared.
    allow_reuse_address = os.name != "nt"

    def server_bind(self) -> None:
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def make_server(port: int = PORT, roots: list[Path] | None = None, data: Path | None = None) -> Server:
    httpd = Server(("127.0.0.1", port), Handler)
    httpd.token = secrets.token_urlsafe(32)
    httpd.board = lists.Dashboard(roots, data)
    return httpd


def ours(port: int) -> bool:
    """The port already answers as this dashboard."""
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/health", headers={"Host": f"127.0.0.1:{port}"})
        with urllib.request.urlopen(req, timeout=2) as resp:
            return json.loads(resp.read().decode("utf-8")).get("app") == "owner-dashboard"
    except (OSError, ValueError):
        return False


def alert(text: str) -> None:
    """A message box in front of every window, until OK (Windows; elsewhere the printed line is all)."""
    if os.name == "nt":
        import ctypes
        # MB_ICONERROR | MB_SYSTEMMODAL | MB_SETFOREGROUND | MB_TOPMOST
        ctypes.windll.user32.MessageBoxW(None, text, "Owner tasks", 0x10 | 0x1000 | 0x10000 | 0x40000)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="The owner's dashboard over every .docs/owner-task.md.")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--root", action="append", type=Path, help="a project folder (repeatable; replaces the list)")
    ap.add_argument("--data", type=Path, help="the dashboard's own folder (default ~/.claude/asdev-dashboard)")
    ap.add_argument("--open", action="store_true", help="open the page in the browser")
    ap.add_argument("--alert", action="store_true",
                    help="when it cannot start, also say so in a message box on screen (the launcher's window "
                         "is minimised, so its text alone goes unseen)")
    args = ap.parse_args(argv)
    url = f"http://127.0.0.1:{args.port}/"
    try:
        httpd = make_server(args.port, args.root, args.data)
    except OSError:
        if ours(args.port):
            if args.open:
                webbrowser.open(url)
            print(f"owner-dashboard: already running at {url}")
            return 0
        why = f"Port {args.port} is held by another program, so the owner dashboard did not start. Close that program and start it again."
        print(f"owner-dashboard: {why}", file=sys.stderr)
        if args.alert:
            alert(why)
        return 2
    print(f"owner-dashboard: {url} (close this window to stop it)")
    if args.open:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
