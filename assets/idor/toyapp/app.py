"""Toy staff portal with three planted broken-authorization bugs.

    python3 app.py          # serves http://127.0.0.1:8890

Every handler below authenticates the caller (a session cookie names who you are),
then fetches exactly the object the id names. None of them checks whether the caller
may see that object. So the data flow is correct and the access check is absent.
  1. /note/<id>      fetches a note by id, with no owner check (read another user's note).
  2. /invoice?id=    fetches an invoice by id, with no owner check (enumerable key).
  3. /admin/users    returns the staff roster to any logged-in account, with no role check.
The fix for 1 and 2 binds the fetch to the current user (WHERE owner = me). The fix for 3
checks the caller's role. An unguessable id would be defense in depth, not the fix.
"""
import os
import secrets
import sqlite3
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlparse


def db():
    c = sqlite3.connect(":memory:")
    c.executescript("""
        CREATE TABLE users (id INTEGER, username TEXT, password TEXT, role TEXT);
        CREATE TABLE notes (id INTEGER, owner TEXT, body TEXT);
        CREATE TABLE invoices (id INTEGER, owner TEXT, detail TEXT);
        INSERT INTO users VALUES (1,'alice','alice123','staff'),
                                 (2,'bob','bob123','staff'),
                                 (3,'root','root123','admin');
        INSERT INTO notes VALUES (1,'alice','Pick up the office key from reception.'),
                                 (2,'bob','Prod DB password is hunter2-prod-9931.'),
                                 (3,'alice','Reimburse the conference hotel.');
        INSERT INTO invoices VALUES (1001,'alice','Invoice 1001: $320 travel, approved.'),
                                    (1002,'bob','Invoice 1002: $4,200 to Acme Consulting.');
    """)
    return c


# token -> username. A real app would sign a session; the bugs here are about
# authorization, not session handling, so an in-memory map keeps the app small.
SESSIONS = {}

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Staff Portal</title>
<style>body{{font-family:sans-serif;max-width:40rem;margin:2rem auto}}
td,th{{text-align:left;padding:.2rem .8rem}} input{{padding:.3rem}}
.who{{color:#555}} pre{{background:#f4f4f4;padding:.6rem}}</style></head><body>
<h1>Staff Portal</h1>
{body}
</body></html>"""


def table(rows, cols):
    head = "".join(f"<th>{escape(c)}</th>" for c in cols)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in r) + "</tr>"
                   for r in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


class App(BaseHTTPRequestHandler):
    def reply(self, body, code=200, set_cookie=None):
        data = PAGE.format(body=body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if set_cookie is not None:
            self.send_header("Set-Cookie", f"sid={set_cookie}; Path=/; HttpOnly")
        self.end_headers()
        self.wfile.write(data)

    def whoami(self):
        raw = self.headers.get("Cookie", "")
        if not raw:
            return None
        sid = SimpleCookie(raw).get("sid")
        return SESSIONS.get(sid.value) if sid else None

    def home(self, con, user):
        if not user:
            return self.reply(
                '<form method="post" action="/login">'
                '<p>Username <input name="user" value="alice"></p>'
                '<p>Password <input name="pass" type="password" value="alice123"></p>'
                '<button>Log in</button></form>'
                '<p class="who">Accounts: alice / alice123 and bob / bob123.</p>')
        rows = con.execute("SELECT id, body FROM notes WHERE owner = ?", (user,)).fetchall()
        mine = "".join(f'<li><a href="/note/{i}">note {i}</a>: {escape(b)}</li>'
                       for i, b in rows)
        return self.reply(
            f'<p class="who">Logged in as <b>{escape(user)}</b>. '
            f'<a href="/logout">log out</a></p>'
            f'<h2>Your notes</h2><ul>{mine}</ul>'
            f'<p><a href="/invoice?id=1001">your invoice</a> &middot; '
            f'<a href="/admin/users">staff roster</a></p>')

    def do_GET(self):
        u = urlparse(self.path)
        p = {k: v[0] for k, v in parse_qs(u.query).items()}
        user = self.whoami()
        con = db()
        try:
            if u.path in ("/", ""):
                return self.home(con, user)
            if u.path == "/logout":
                return self.reply('<p>Logged out. <a href="/">home</a></p>', set_cookie="")

            # Everything below requires a login, and nothing below checks ownership.
            if not user:
                return self.reply('<p>Please <a href="/">log in</a>.</p>', 401)

            if u.path.startswith("/note/"):
                nid = u.path.split("/note/", 1)[1]
                row = con.execute(                                       # bug 1
                    "SELECT owner, body FROM notes WHERE id = ?", (nid,)).fetchone()
                if not row:
                    return self.reply("<p>no such note</p>", 404)
                return self.reply(f"<h2>Note {escape(nid)}</h2>"
                                  f'<p class="who">owner: {escape(row[0])}</p>'
                                  f"<pre>{escape(row[1])}</pre>")
            if u.path == "/invoice":
                iid = p.get("id", "")
                row = con.execute(                                       # bug 2
                    "SELECT owner, detail FROM invoices WHERE id = ?", (iid,)).fetchone()
                if not row:
                    return self.reply("<p>no such invoice</p>", 404)
                return self.reply(f"<h2>Invoice {escape(iid)}</h2>"
                                  f'<p class="who">owner: {escape(row[0])}</p>'
                                  f"<pre>{escape(row[1])}</pre>")
            if u.path == "/admin/users":
                rows = con.execute(                                      # bug 3
                    "SELECT username, role FROM users").fetchall()
                return self.reply("<h2>Staff roster</h2>"
                                  + table(rows, ["username", "role"]))
            return self.reply("<p>not found</p>", 404)
        finally:
            con.close()

    def do_POST(self):
        if urlparse(self.path).path != "/login":
            return self.reply("<p>not found</p>", 404)
        n = int(self.headers.get("Content-Length", 0))
        p = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode()).items()}
        con = db()
        try:
            row = con.execute(
                "SELECT username FROM users WHERE username = ? AND password = ?",
                (p.get("user", ""), p.get("pass", ""))).fetchone()
            if not row:
                return self.reply('<p>Login failed. <a href="/">try again</a></p>', 401)
            token = secrets.token_hex(16)
            SESSIONS[token] = row[0]
            return self.reply('<p>Logged in. <a href="/">continue</a></p>',
                              set_cookie=token)
        finally:
            con.close()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    print("Staff Portal on http://127.0.0.1:8890")
    HTTPServer((host, 8890), App).serve_forever()
