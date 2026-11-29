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
if __name__ == "__main__": unittest.main()
