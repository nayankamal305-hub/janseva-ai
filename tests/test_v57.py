from app.db import guard_test_database_url as _g; _g()
import os
import re
import unittest

from app import sevjobs

STATIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "static")


def _read(n):
    with open(os.path.join(STATIC, n), encoding="utf-8") as f:
        return f.read()


class TestV57(unittest.TestCase):
    def test_level_hint_from_post_name(self):
        self.assertIn("10th", sevjobs.level_hint("Railway Group D Online Form"))
        self.assertIn("12th", sevjobs.level_hint("SSC CHSL 2026"))
        self.assertEqual(sevjobs.level_hint("Some Board Notice"), "")

    def test_header_simplified_and_state_in_footer(self):
        h = _read("seva.html")
        for gone in ("tMotion", "tFont", "tContrast"):
            self.assertNotIn('id="%s"' % gone, h)
        self.assertIn('id="tDark"', h)
        self.assertIn('id="langSel"', h)
        hero = h[:h.index('id="topSchemes"')]
        self.assertIn('id="stateSel"', hero)
        self.assertNotIn('id="stateSel"', h[h.index("<footer"):])

    def test_no_reveal_on_tall_sections(self):
        h = _read("seva.html")
        seg = h[h.index('id="schemes"'):h.index('id="how"')]
        self.assertNotIn("reveal", seg)

    def test_apply_wa_in_all_languages(self):
        i = _read("seva-i18n.js")
        self.assertEqual(len(re.findall(r'"apply\.wa"', i)), 8)
        self.assertEqual(len(re.findall(r'"apply\.note"', i)), 8)

    def test_login_has_password_and_operator_link(self):
        d = _read("seva-dash.html")
        self.assertIn('id="doLogin"', d)
        self.assertIn('id="lpw"', d)
        self.assertIn('href="/op"', d)
        self.assertIn('href="/op"', _read("seva.html"))


if __name__ == "__main__":
    unittest.main()
