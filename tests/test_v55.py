from app.db import guard_test_database_url as _g; _g()
"""v5.5: cache freshness for returning users, dark mode, MyScheme card.

Kamal's phone showed a stale/broken site: old HTML/JS mixed by the 24h
HTTP cache on static assets plus no service-worker update handling. These
tests pin the fixes: no-store on HTML/sw.js/JS/CSS, the worker revalidating
with cache:'no-cache', pages reloading once on controllerchange, dark mode
wired, and the MyScheme discovery card present.
"""
import os
import re
import tempfile
import threading
import unittest
import urllib.request

from http.server import ThreadingHTTPServer

from app.db import DB
from app.service import Service
from app.server import make_handler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "app", "static")


class CacheHeaderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        svc = Service(DB(os.path.join(tempfile.mkdtemp(), "s.db")), env={})
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(svc, "", 600))
        cls.port = cls.srv.server_address[1]
        cls.th = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.th.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def header(self, path):
        r = urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path), timeout=10)
        return r.headers.get("Cache-Control") or ""

    def test_html_pages_are_no_store(self):
        for path in ("/", "/app", "/admin", "/op", "/dashboard"):
            self.assertIn("no-store", self.header(path), path)

    def test_sw_js_is_no_store(self):
        self.assertIn("no-store", self.header("/sw.js"))

    def test_code_assets_are_no_store(self):
        for path in ("/static/seva.js", "/static/seva.css", "/static/seva-i18n.js", "/static/app.js"):
            self.assertIn("no-store", self.header(path), path)

    def test_images_stay_cached(self):
        cc = self.header("/static/brand/logo.svg")
        self.assertNotIn("no-store", cc)


class ServiceWorkerTest(unittest.TestCase):
    def test_sw_revalidates_and_claims(self):
        r = urllib.request.urlopen  # not needed; read from server source for the exact served string
        src = open(os.path.join(ROOT, "app", "server.py"), encoding="utf-8").read()
        m = re.search(r'if path == "/sw\.js": return self\._send\(200, "(.*?)"\.encode\(\)', src)
        self.assertTrue(m, "sw.js route missing")
        sw = m.group(1).encode().decode("unicode_escape")
        self.assertIn("skipWaiting", sw)
        self.assertIn("clients.claim", sw)
        self.assertIn("cache:'no-cache'", sw)
        self.assertIn("jansevaai-v65", sw)

    def test_pages_reload_once_on_controllerchange(self):
        for fn in ("seva.js", "app.js"):
            js = open(os.path.join(STATIC, fn), encoding="utf-8").read()
            self.assertIn("controllerchange", js, fn)
            self.assertIn("reg.update()", js, fn)
            self.assertIn("_reloaded", js, fn)


class DarkModeTest(unittest.TestCase):
    def test_dark_css_present(self):
        css = open(os.path.join(STATIC, "seva.css"), encoding="utf-8").read()
        self.assertIn("html.dark", css)
        self.assertIn("color-scheme:dark", css)

    def test_toggle_button_and_antiflash(self):
        html = open(os.path.join(STATIC, "seva.html"), encoding="utf-8").read()
        self.assertIn('id="tDark"', html)
        self.assertIn('localStorage.getItem("seva-dark")', html)  # anti-flash head script
        self.assertIn("prefers-color-scheme: dark", html)

    def test_toggle_bound_in_js(self):
        js = open(os.path.join(STATIC, "seva.js"), encoding="utf-8").read()
        self.assertIn('"#tDark"', js)
        self.assertIn("seva-dark", js)
        self.assertIn("prefers-color-scheme: dark", js)


class MySchemeCardTest(unittest.TestCase):
    def test_card_markup_and_keys(self):
        html = open(os.path.join(STATIC, "seva.html"), encoding="utf-8").read()
        self.assertIn("mscard", html)
        self.assertIn('data-i18n="sch.myschemeT"', html)
        self.assertIn("https://myscheme.gov.in", html)
        i18n = open(os.path.join(STATIC, "seva-i18n.js"), encoding="utf-8").read()
        for key in ('"sch.myschemeT"', '"sch.myschemeD"', '"sch.myschemeGo"'):
            self.assertEqual(i18n.count(key), 8, key + " must exist in all 8 languages")
        css = open(os.path.join(STATIC, "seva.css"), encoding="utf-8").read()
        self.assertIn(".mscard", css)


if __name__ == "__main__":
    unittest.main()
