"""The deployment probe must not report success for wrong revisions or insecure login."""
import importlib.util
import json
import unittest
from email.message import Message
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "release_smoke", Path(__file__).resolve().parents[1] / "deploy" / "release-smoke.py"
)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)
ORIGIN = "https://hub.example.test"
COMMIT = "0123456789abcdef0123456789abcdef01234567"


class ReleaseSmokeTests(unittest.TestCase):
    def check(self, name, code, body=b"", **headers):
        h = Message()
        for k, v in headers.items():
            h[k.replace("_", "-")] = v
        return smoke.rules(ORIGIN, COMMIT)[name][1](code, h, body)

    def test_health_requires_healthy_and_correct_revision(self):
        check = "Live health and expected commit"
        payload = lambda ok, sha: json.dumps({"ok": ok, "commit": sha}).encode()
        self.assertTrue(self.check(check, 200, payload(True, COMMIT[:12])))
        for code, ok, sha in [(503, True, COMMIT), (200, False, COMMIT),
                              (200, True, "badbadbadbad"), (200, True, "0123")]:
            self.assertFalse(self.check(check, code, payload(ok, sha)))

    def test_admin_rejects_success_or_unrelated_html(self):
        name = "Admin health data requires sign-in"
        self.assertTrue(self.check(name, 401, Content_Type="application/json"))
        self.assertFalse(self.check(name, 200, Content_Type="application/json"))
        self.assertFalse(self.check(name, 403, Content_Type="text/html"))

    def test_oauth_requires_exact_origin_and_secure_cookie(self):
        n = "Staff Google callback and state cookie"
        where = "https://accounts.google.com/o/oauth2/v2/auth?redirect_uri=" + ORIGIN + "/auth/google/callback"
        cookie = "sgw_oauth=fixture; Secure; HttpOnly; SameSite=Lax"
        self.assertTrue(self.check(n, 302, Location=where, Set_Cookie=cookie))
        self.assertFalse(self.check(n, 302, Location=where, Set_Cookie=cookie.replace(" Secure;", "")))
        self.assertFalse(self.check(n, 302, Location=where.replace("accounts.google.com", "fake.example.test"), Set_Cookie=cookie))
        self.assertFalse(self.check(n, 302, Location=where.replace(ORIGIN, "https://other.example.test"), Set_Cookie=cookie))
