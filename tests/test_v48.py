from app.db import guard_test_database_url as _g; _g()
# v4.8: state-first scheme browsing (category/priority columns) + government jobs section
# (official-source indexing, dedupe, honest stale handling). No network: the fetcher is patched.
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db import DB
from app import seva, sevjobs, sevadmin

FIX = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "en_alljobs_sample.html"), encoding="utf-8").read()


def fresh_db():
    return DB(os.path.join(tempfile.mkdtemp(), "v48.db"))


class TestSchemeBrowsing(unittest.TestCase):
    def setUp(self):
        self.db = fresh_db()
        seva.seed(self.db)

    def test_migration_adds_category_and_priority(self):
        s = self.db.one("SELECT category, priority FROM schemes WHERE slug='pm-kisan'")
        self.assertEqual(s["category"], "agriculture")
        self.assertEqual(s["priority"], 10)

    def test_catalog_exposes_state_and_category(self):
        c = seva.catalog(self.db)
        self.assertTrue(c["schemes"])
        for s in c["schemes"]:
            self.assertIn("state", s)
            self.assertIn("category", s)
            self.assertIn("priority", s)

    def test_admin_upsert_scheme_sets_category(self):
        r = sevadmin.upsert_scheme(self.db, {"slug": "test-scheme", "name": "Test Scheme",
                                             "link": "https://example.gov.in", "category": "health",
                                             "priority": 5, "state": "Maharashtra"}, {"name": "t"})
        self.assertTrue(r["created"])
        s = self.db.one("SELECT category, priority, state FROM schemes WHERE slug='test-scheme'")
        self.assertEqual((s["category"], s["priority"], s["state"]), ("health", 5, "Maharashtra"))


class TestJobsParsing(unittest.TestCase):
    def test_parse_alljobs_rows(self):
        items = sevjobs.parse_alljobs(FIX)
        self.assertEqual(len(items), 4)  # the bad-date row is skipped
        by_org = {i["org"]: i for i in items}
        tgt = by_org["SAINIK SCHOOL NAGROTA, SAINIK SCHOOLS SOCIETY, MINISTRY OF DEFENCE"]
        self.assertEqual(tgt["issued"], "2026-11-02")   # day-first despite the page header
        self.assertEqual(tgt["last_date"], "2026-11-21")
        self.assertTrue(tgt["link"].startswith("https://employmentnews.gov.in/"))
        self.assertEqual(tgt["state"], "")              # no state name in text: no guess
        an = by_org["ANDAMAN AND NICOBAR ADMINISTRATION SECRETARIAT"]
        self.assertEqual(an["state"], "Andaman and Nicobar Islands")
        mh = by_org["MAHARASHTRA STATE ELECTRICITY DISTRIBUTION CO LTD"]
        self.assertEqual(mh["state"], "Maharashtra")
        for i in items:
            self.assertEqual(i["source"], sevjobs.SOURCE_NAME)
            self.assertEqual(i["source_url"], sevjobs.SOURCE_URL)

    def test_parse_garbage_is_empty_not_crash(self):
        self.assertEqual(sevjobs.parse_alljobs("<html><body>no table</body></html>"), [])
        self.assertEqual(sevjobs.parse_alljobs(""), [])


class TestJobsStore(unittest.TestCase):
    def setUp(self):
        self.db = fresh_db()
        self._orig_fetch = sevjobs._fetch_html
        sevjobs._fetch_html = lambda url: FIX

    def tearDown(self):
        sevjobs._fetch_html = self._orig_fetch

    def test_refresh_upserts_and_dedupes(self):
        r1 = sevjobs.refresh(self.db, force=True)
        self.assertTrue(r1["refreshed"])
        self.assertEqual(r1["fetched"], 4)
        self.assertEqual(r1["added"], 4)
        r2 = sevjobs.refresh(self.db, force=True)
        self.assertEqual(r2["added"], 0)
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM gov_jobs")["c"], 4)

    def test_payload_meta_is_honest(self):
        p = sevjobs.jobs_payload(self.db, include_expired="1")  # stale -> refresh happens inline
        self.assertTrue(p["ok"])
        self.assertEqual(len(p["items"]), 4)
        self.assertEqual(p["total"], 4)
        m = p["meta"]
        self.assertEqual(m["source"], sevjobs.SOURCE_NAME)
        self.assertEqual(m["publisher_cadence"], "weekly")
        self.assertTrue(m["fetched_at"])
        self.assertFalse(m["stale"])
        self.assertEqual(m["last_error"], "")
        # sorted newest first
        self.assertEqual(p["items"][0]["issued"], "2026-11-02")

    def test_failed_fetch_serves_saved_with_stale_flag(self):
        sevjobs.refresh(self.db, force=True)
        sevjobs._fetch_html = lambda url: (_ for _ in ()).throw(IOError("down"))
        self.db.run("DELETE FROM settings WHERE key='jobs_last_ok'")  # force a refresh attempt
        p = sevjobs.jobs_payload(self.db, include_expired="1")
        self.assertEqual(len(p["items"]), 4)          # old data still served
        self.assertTrue(p["meta"]["stale"])           # honestly flagged
        self.assertTrue(p["meta"]["last_error"])

    def test_empty_db_payload_is_honest(self):
        sevjobs._fetch_html = lambda url: (_ for _ in ()).throw(IOError("down"))
        p = sevjobs.jobs_payload(self.db)
        self.assertEqual(p["items"], [])
        self.assertEqual(p["total"], 0)
        self.assertTrue(p["meta"]["stale"])

    def test_expired_hidden_by_default_open_first(self):
        sevjobs.refresh(self.db, force=True)  # fixture: all 4 listings expired before today
        self.db.run("INSERT INTO gov_jobs(uid,title,org,state,kind,last_date,issued,link,source,source_url,fetched_at)"
                    " VALUES('open1','OPEN POST','OPEN ORG','','Recruitment','2027-01-15','2026-11-28','https://x.gov.in','s','u','2026-11-29')")
        p = sevjobs.jobs_payload(self.db)
        self.assertEqual([i["uid"] for i in p["items"]], ["open1"])  # only the open one
        self.assertEqual(p["total"], 1)
        self.assertEqual(p["meta"]["expired_hidden"], 4)
        p2 = sevjobs.jobs_payload(self.db, include_expired="1")
        self.assertEqual(len(p2["items"]), 5)
        self.assertEqual(p2["items"][0]["uid"], "open1")  # open still first
        self.assertEqual(p2["total"], 5)

    def test_overview_reports_jobs(self):
        sevjobs.refresh(self.db, force=True)
        o = sevadmin.overview(self.db)
        self.assertEqual(o["jobs"], 4)
        self.assertTrue(o["jobs_last_fetch"])
        self.assertEqual(o["jobs_last_error"], "")


if __name__ == "__main__":
    unittest.main()
