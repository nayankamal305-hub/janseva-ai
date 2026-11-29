from app.db import guard_test_database_url as _g; _g()
"""v5.3: jobs prebuilt pipeline + 'not a government site' claim ban.

1. The scheduled GitHub Action publishes data/jobs.json (sources block Render's
   IPs). refresh() must prefer it and fall back to live source fetches.
2. The 'not a government site' claim strings (removed from main by the deploy
   agent) must never reappear in served static pages.
"""
import json
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "app", "static")

from app import sevjobs
from app.db import DB

# (string, case_insensitive): phrases match any case; i18n keys are case-sensitive
# so the internal staff consoles' CSS class "notgov" (kept on main) is not flagged.
BANNED = [
    ("not a government site", True),
    ("not a government website", True),
    ("not government data", True),
    ("sandbox build", True),
    ("notGov", False),
    ("chip.notgov", False),
    ("सरकारी साइट नहीं", False),
    ("सरकारी वेबसाइट नहीं", False),
]

FIXTURES = {
    sevjobs.SR_URL: "sarkariresult_sample.html",
    sevjobs.FJA_URL: "freejobalert_sample.html",
    sevjobs.SOURCE_URL: "en_alljobs_sample.html",
}


def _fixture_fetch(url):
    fn = FIXTURES.get(url)
    if not fn:
        return "<html><body>nothing</body></html>"
    with open(os.path.join(ROOT, "tests", fn), encoding="utf-8") as f:
        return f.read()


class NoGovClaimTest(unittest.TestCase):
    def test_served_static_pages_have_no_gov_claim_strings(self):
        hits = []
        for dirpath, _dirs, files in os.walk(STATIC):
            for fn in files:
                if not fn.endswith((".html", ".js", ".css", ".json", ".svg", ".webmanifest")):
                    continue
                path = os.path.join(dirpath, fn)
                text = open(path, encoding="utf-8", errors="replace").read()
                low = text.lower()
                for b, ci in BANNED:
                    if (b.lower() in low) if ci else (b in text):
                        hits.append("%s: %s" % (os.path.relpath(path, STATIC), b))
        self.assertEqual(hits, [], "banned 'not a government site' claims reintroduced")


class PrebuiltParseTest(unittest.TestCase):
    def test_valid_payload(self):
        items = sevjobs._read_prebuilt_text(json.dumps({"fetched_at": "2026-11-29T00:00:00+00:00",
                                                        "items": [{"uid": "u1", "title": "T", "link": "https://x"}]}))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["uid"], "u1")
        self.assertEqual(items[0]["source"], "")

    def test_garbage_rejected(self):
        for bad in ("not json", "{}", '{"items": []}', '{"items": [{"x": 1}]}', "[1]"):
            with self.assertRaises(Exception, msg=bad):
                sevjobs._read_prebuilt_text(bad)


class RefreshPipelineTest(unittest.TestCase):
    def setUp(self):
        self.db = DB(os.path.join(tempfile.mkdtemp(), "t.db"))
        self._orig_prebuilt = sevjobs._load_prebuilt
        self._orig_fetch = sevjobs._fetch_html

    def tearDown(self):
        sevjobs._load_prebuilt = self._orig_prebuilt
        sevjobs._fetch_html = self._orig_fetch

    def test_prebuilt_preferred_over_live(self):
        items = [{"uid": "pb1", "title": "Prebuilt Job", "org": "", "state": "", "kind": "",
                  "last_date": "", "issued": "", "link": "https://example.gov.in/x",
                  "source": "Sarkari Result (sarkariresult.com)", "source_url": sevjobs.SR_URL}]
        sevjobs._load_prebuilt = lambda: (items, "github-actions")
        sevjobs._fetch_html = lambda url: (_ for _ in ()).throw(AssertionError("live fetch must not run"))
        r = sevjobs.refresh(self.db, force=True)
        self.assertEqual(r["origin"], "github-actions")
        self.assertEqual(r["added"], 1)
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM gov_jobs")["c"], 1)
        self.assertEqual(sevjobs._get_setting(self.db, "jobs_last_error"), "")

    def test_fallback_to_live_when_prebuilt_unavailable(self):
        def _boom():
            raise OSError("no prebuilt")
        sevjobs._load_prebuilt = _boom
        sevjobs._fetch_html = _fixture_fetch
        r = sevjobs.refresh(self.db, force=True)
        self.assertGreaterEqual(r["fetched"], 40)
        self.assertNotIn("origin", r)
        n = self.db.one("SELECT COUNT(*) c FROM gov_jobs")["c"]
        self.assertGreaterEqual(n, 40)
        srcs = {row["source"] for row in self.db.all("SELECT DISTINCT source FROM gov_jobs")}
        self.assertTrue(any("Sarkari Result" in s for s in srcs), srcs)

    def test_all_dead_still_flags_error(self):
        def _boom():
            raise OSError("no prebuilt")
        sevjobs._load_prebuilt = _boom
        sevjobs._fetch_html = lambda url: (_ for _ in ()).throw(OSError("blocked"))
        r = sevjobs.refresh(self.db, force=True)
        self.assertIn("error", r)
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM gov_jobs")["c"], 0)


class WorkflowFileTest(unittest.TestCase):
    def test_workflow_and_script_present(self):
        wf = os.path.join(ROOT, ".github", "workflows", "jobs.yml")
        self.assertTrue(os.path.exists(wf), "workflow missing")
        text = open(wf, encoding="utf-8").read()
        for needle in ("schedule:", "cron:", "scripts/fetch_jobs.py", "data/jobs.json", "contents: write"):
            self.assertIn(needle, text)
        self.assertTrue(os.path.exists(os.path.join(ROOT, "scripts", "fetch_jobs.py")))

    def test_fetch_jobs_collect_and_write(self):
        sys_path_added = False
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "fetch_jobs", os.path.join(ROOT, "scripts", "fetch_jobs.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        items, errors = mod.collect(fetch_html=_fixture_fetch)
        self.assertGreaterEqual(len(items), 40)
        out = os.path.join(tempfile.mkdtemp(), "jobs.json")
        self.assertEqual(mod.write_jobs(items, errors, out_path=out), 0)
        payload = json.load(open(out, encoding="utf-8"))
        self.assertEqual(len(payload["items"]), len(items))
        # zero items must never clobber an existing file
        self.assertEqual(mod.write_jobs([], ["all dead"], out_path=out), 0)
        self.assertEqual(len(json.load(open(out, encoding="utf-8"))["items"]), len(items))

    def test_bundled_jobs_json_valid(self):
        path = os.path.join(ROOT, "data", "jobs.json")
        self.assertTrue(os.path.exists(path), "bundled data/jobs.json missing")
        items = sevjobs._read_prebuilt_text(open(path, encoding="utf-8").read())
        self.assertGreaterEqual(len(items), 20)


if __name__ == "__main__":
    unittest.main()
