from app.db import guard_test_database_url as _g; _g()
import unittest

from app import sevscheme


class TestTop(unittest.TestCase):
    def test_top_state_and_central(self):
        for st in ("Maharashtra", "Bihar", "Tamil Nadu"):
            r = sevscheme.top(st, 6, today="2026-11-29")
            self.assertTrue(r["ok"])
            self.assertGreater(r["state_total"], 0, st)
            self.assertLessEqual(len(r["state_items"]), 6)
            for c in r["state_items"]:
                self.assertIn(st, c["state"])
                self.assertTrue(c["url"].startswith("https://www.myscheme.gov.in/schemes/"))
            self.assertGreaterEqual(len(r["central_items"]), 5)
            for c in r["central_items"]:
                self.assertTrue(c["name"])

    def test_no_state_still_has_central(self):
        r = sevscheme.top("", 6)
        self.assertEqual(r["state_items"], [])
        self.assertGreater(len(r["central_items"]), 0)

    def test_expired_hidden(self):
        r = sevscheme.top("Bihar", 20, today="2999-01-01")
        for c in r["state_items"]:
            self.assertTrue(not c["close"] or c["close"] >= "2999-01-01")
