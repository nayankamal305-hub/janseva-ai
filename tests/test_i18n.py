from app.db import guard_test_database_url as _g; _g()
"""i18n integrity: no raw translation key may ever reach the UI.

Two guarantees:
1. Every language block defines exactly the same key set.
2. Every scheme category in the seeded database has a schcat.<category>
   translation in every language (the category chip and card badge build
   their key dynamically as "schcat." + category, so a missing key would
   render the raw key text to citizens).
"""
import json
import os
import re
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I18N = os.path.join(ROOT, "app", "static", "seva-i18n.js")


def lang_keysets():
    src = open(I18N, encoding="utf-8").read()
    parts = re.split(r'(?m)^"([a-z]{2})":\{\n', src)
    sets = {}
    for i in range(1, len(parts), 2):
        body = parts[i + 1].split("\n},", 1)[0]
        sets[parts[i]] = dict(re.findall(r'"([a-z][a-zA-Z0-9.]*)"\s*:\s*"((?:[^"\\]|\\.)*)"', body))
    return sets


class I18nIntegrityTest(unittest.TestCase):
    def test_all_languages_define_identical_keys(self):
        sets = lang_keysets()
        self.assertGreaterEqual(len(sets), 8, "expected 8 language blocks")
        base_lang = sorted(sets)[0]
        base = set(sets[base_lang])
        for lang, kv in sets.items():
            self.assertEqual(set(kv), base, f"{lang} key set differs from {base_lang}: "
                                            f"missing={sorted(base - set(kv))[:5]} extra={sorted(set(kv) - base)[:5]}")

    def test_no_empty_translation_values(self):
        for lang, kv in lang_keysets().items():
            empties = [k for k, v in kv.items() if not v.strip()]
            self.assertEqual(empties, [], f"{lang} has empty translations")

    def test_every_seeded_category_is_translated(self):
        from app.db import DB
        from app import seva
        tmp = tempfile.mkdtemp()
        db = DB(os.path.join(tmp, "t.sqlite3"))
        seva.seed(db)
        cats = [r["category"] for r in db.all("SELECT DISTINCT category FROM schemes WHERE category IS NOT NULL AND category <> ''")]
        self.assertTrue(cats, "seed produced no categories")
        sets = lang_keysets()
        for lang, kv in sets.items():
            for cat in cats:
                key = "schcat." + cat
                self.assertIn(key, kv, f"category '{cat}' has no translation in {lang} (would render raw key)")
                self.assertTrue(kv[key].strip(), f"{key} empty in {lang}")

    def test_state_scheme_files_categories_translated(self):
        folder = os.path.join(ROOT, "data", "state-schemes")
        cats = set()
        for fn in os.listdir(folder):
            if not fn.endswith(".json"):
                continue
            data = json.load(open(os.path.join(folder, fn), encoding="utf-8"))
            for s in data.get("schemes", []):
                if s.get("category"):
                    cats.add(s["category"])
        sets = lang_keysets()
        for lang, kv in sets.items():
            for cat in cats:
                self.assertIn("schcat." + cat, kv, f"state-scheme category '{cat}' missing in {lang}")


if __name__ == "__main__":
    unittest.main()
