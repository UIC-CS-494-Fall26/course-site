"""Confirm an IDOR finding with a safe, read-only cross-account read. Localhost only.

  # cross: log in as the attacker, request the victim's object, look for the victim's secret
  python3 probe.py cross http://127.0.0.1:8890 /note/2 \
      --as alice:alice123 --secret hunter2-prod-9931

  # compare: log in as two accounts, request the same object as each, report if the bytes match
  python3 probe.py compare http://127.0.0.1:8890 /note/2 \
      --a alice:alice123 --b bob:bob123

The proof of IDOR is one account reading another account's object. The `cross` mode logs
in as the attacker account, requests an object that belongs to the victim account, and
reports whether the victim's private marker (--secret) appears in the response. The
`compare` mode needs no secret: when two different accounts receive the same bytes for the
same object, the object is not scoped to its owner.

The only POST this sends is the login that authenticates an account. It never writes,
deletes, or changes data, and it refuses any host other than localhost. The default login
is a form POST to /login with fields `user` and `pass`; adjust --login, --user-field, and
--pass-field for an app that differs.
"""
import argparse
import sys
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar
from urllib.error import HTTPError


def guard(base):
    host = urllib.parse.urlparse(base).hostname
    if host not in ("127.0.0.1", "localhost"):
        sys.exit("probe.py only sends requests to localhost targets")


def opener():
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))


def login(op, base, creds, path, uf, pf):
    user, _, pw = creds.partition(":")
    data = urllib.parse.urlencode({uf: user, pf: pw}).encode()
    try:
        op.open(base + path, data=data, timeout=5).read()
    except HTTPError as e:
        e.read()
    return user


def get(op, url):
    try:
        with op.open(url, timeout=5) as r:
            return r.status, r.read().decode(errors="replace")
    except HTTPError as e:
        return e.code, e.read().decode(errors="replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["cross", "compare"])
    ap.add_argument("base")
    ap.add_argument("path")
    ap.add_argument("--as", dest="attacker", help="attacker creds user:pass (cross mode)")
    ap.add_argument("--secret", help="the victim's private marker to look for (cross mode)")
    ap.add_argument("--a", help="first account user:pass (compare mode)")
    ap.add_argument("--b", help="second account user:pass (compare mode)")
    ap.add_argument("--login", default="/login")
    ap.add_argument("--user-field", default="user")
    ap.add_argument("--pass-field", default="pass")
    a = ap.parse_args()
    guard(a.base)
    url = a.base + a.path

    if a.mode == "cross":
        if not a.attacker or not a.secret:
            sys.exit("cross mode needs --as user:pass and --secret TEXT")
        op = opener()
        who = login(op, a.base, a.attacker, a.login, a.user_field, a.pass_field)
        code, body = get(op, url)
        hit = a.secret in body
        print(f"cross-account read as {who}: HTTP {code}")
        print(f"  victim's secret in response: {'FOUND' if hit else 'not found'}")
        print("=> IDOR confirmed" if hit else "=> no cross-account leak")
        return

    if not a.a or not a.b:
        sys.exit("compare mode needs --a user:pass and --b user:pass")
    opa, opb = opener(), opener()
    wa = login(opa, a.base, a.a, a.login, a.user_field, a.pass_field)
    wb = login(opb, a.base, a.b, a.login, a.user_field, a.pass_field)
    ca, ba = get(opa, url)
    cb, bb = get(opb, url)
    print(f"as {wa}: HTTP {ca}, {len(ba)} bytes")
    print(f"as {wb}: HTTP {cb}, {len(bb)} bytes")
    same = ca < 400 and cb < 400 and ba == bb
    print("=> IDOR likely: two accounts received the same object" if same
          else "=> no shared object: responses differ or one was denied")


if __name__ == "__main__":
    main()
