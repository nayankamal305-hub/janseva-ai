from app.db import guard_test_database_url as _g; _g()
"""v5.4: every button in the admin/operator consoles must be wired.

The v5.3 live console had a 'Refresh now' button with no handler in
seva-admin.js. These tests fail when any <button id="..."> in the served
console pages has no reference in the matching JS file.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "app", "static")

PAIRS = [
    ("seva-admin.html", "seva-admin.js"),
    ("seva-op.html", "seva-op.js"),
]


class ConsoleButtonsWiredTest(unittest.TestCase):
    def test_every_button_id_is_referenced_in_js(self):
        for html_fn, js_fn in PAIRS:
            html_path, js_path = os.path.join(STATIC, html_fn), os.path.join(STATIC, js_fn)
            if not (os.path.exists(html_path) and os.path.exists(js_path)):
                continue
            html = open(html_path, encoding="utf-8").read()
            js = open(js_path, encoding="utf-8").read()
            ids = re.findall(r'<button[^>]*\bid="([^"]+)"', html)
            self.assertTrue(ids, html_fn + ": no buttons found - pair mapping stale?")
            missing = [i for i in ids if ('"%s"' % i) not in js and ("'%s'" % i) not in js]
            self.assertEqual(missing, [], "%s has unwired buttons: %s" % (html_fn, missing))

    def test_jobs_refresh_button_wired(self):
        js = open(os.path.join(STATIC, "seva-admin.js"), encoding="utf-8").read()
        self.assertIn('"jobsRefresh"', js)
        self.assertIn("/api/seva/admin/jobs/refresh", js)
        self.assertIn('"jobsInfo"', js)


if __name__ == "__main__":
    unittest.main()
