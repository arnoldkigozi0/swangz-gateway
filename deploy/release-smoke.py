#!/usr/bin/env python3
"""Unprivileged HTTPS release smoke. No account, secret, or provider call is used."""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Swangz-Hub-Release-Smoke/1"})
    try:
        response = urllib.request.build_opener(NoRedirect).open(req, timeout=12)
    except urllib.error.HTTPError as err:
        response = err
    with response:
        return response.status, response.headers, response.read(256 * 1024)


def json_object(body):
    try:
        value = json.loads(body)
        return value if isinstance(value, dict) else {}
    except (ValueError, UnicodeError):
        return {}


def rules(base, expected):
    def health(status, headers, body):
        data = json_object(body)
        revision = data.get("commit")
        good = isinstance(revision, str) and re.fullmatch("[a-f0-9]{11,40}", revision) and expected.startswith(revision)
        return status == 200 and data.get("ok") is True and bool(good)
    def shell(status, headers, body):
        return status == 200 and headers.get("Content-Type", "").startswith("text/html") and b"Swangz" in body
    def private(status, headers, body):
        return status in (401, 403) and headers.get("Content-Type", "").startswith("application/json")
    def google_start(status, headers, body):
        dest = urllib.parse.urlsplit(headers.get("Location", ""))
        query = urllib.parse.parse_qs(dest.query)
        state_cookie = next((item for item in headers.get_all("Set-Cookie", []) if item.startswith("sgw_oauth=")), "")
        flags = {p.strip().lower() for p in state_cookie.split(";")[1:]}
        return (status == 302 and dest.scheme == "https" and dest.netloc == "accounts.google.com"
                and query.get("redirect_uri") == [base + "/auth/google/callback"]
                and {"secure", "httponly", "samesite=lax"} <= flags)
    return {
        "Live health and expected commit": ("/healthz", health),
        "Staff page serves HTML": ("/", shell),
        "Admin page serves HTML": ("/admin", shell),
        "Staff data requires sign-in": ("/api/me", private),
        "Admin health data requires sign-in": ("/admin/api/health", private),
        "Google option enabled": ("/auth/options", lambda s, h, b: s == 200 and json_object(b).get("google") is True),
        "Staff Google callback and state cookie": ("/auth/google/start?app=staff", google_start),
        "Admin Google callback and state cookie": ("/auth/google/start?app=admin", google_start),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="the exact public HTTPS origin")
    parser.add_argument("--expect-commit", required=True, help="the expected full 40-character Git commit")
    args = parser.parse_args()
    base = args.url.rstrip("/")
    origin = urllib.parse.urlsplit(base)
    if (origin.scheme != "https" or not origin.hostname or origin.username or origin.password
            or origin.path or origin.query or origin.fragment):
        parser.error("use a plain HTTPS origin with no credentials, path, query or fragment")
    if not re.fullmatch("[0-9a-f]{40}", args.expect_commit):
        parser.error("--expect-commit must be a full lowercase Git SHA")
    def check(item):
        name, (path, predicate) = item
        try:
            status, headers, body = get(base + path)
            return name, bool(predicate(status, headers, body)), f"HTTP {status}"
        except (OSError, ValueError) as err:
            return name, False, type(err).__name__
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(check, rules(base, args.expect_commit).items()))
    for name, ok, detail in outcomes:
        print(f"{'PASS' if ok else 'FAIL'}  {name} ({detail})")
    print("Scope: signed-out checks and OAuth start only; no staff or admin login, live model, or backup check.")
    return int(not all(ok for _, ok, _ in outcomes))


if __name__ == "__main__":
    sys.exit(main())
