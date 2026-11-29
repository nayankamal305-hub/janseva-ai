from app.db import guard_test_database_url as _g; _g()
import re, unittest, pathlib
class T(unittest.TestCase):
    def test_catic_no_emoji(self):
        js = pathlib.Path("app/static/seva.js").read_text()
        m = re.search(r"var CATIC=\{.*?\};", js, re.S)
        self.assertTrue(m)
        self.assertFalse(re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", m.group(0)))
    def test_no_undefined_navy(self):
        css = pathlib.Path("app/static/seva.css").read_text()
        self.assertNotIn("var(--navy)", css)


class RenderTop(unittest.TestCase):
    def test_no_stale_cards_and_retry(self):
        js = pathlib.Path("app/static/seva.js").read_text()
        i = js.index("function renderTop()"); body = js[i:js.index("/* voice for the myScheme", i)]
        self.assertIn('gs.innerHTML=""', body); self.assertIn("go(n+1)", body)
        self.assertIn("st!==STATE", body); self.assertIn("ts.fail", body)
        i18n = pathlib.Path("app/static/seva-i18n.js").read_text()
        self.assertEqual(i18n.count('"ts.fail"'), 8); self.assertEqual(i18n.count('"ts.load"'), 8)
if __name__ == "__main__": unittest.main()
