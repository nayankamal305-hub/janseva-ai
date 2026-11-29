from app.db import guard_test_database_url as _g; _g()
# v4.8: state-first scheme browsing (category/priority columns) + government jobs section
# (official-source indexing, dedupe, honest stale handling). No network: the fetcher is patched.
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db import DB
from app import seva, sevjobs, sevadmin

FIX = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "en_alljobs_sample.html"), encoding="utf-8").read()
UFIX = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "upsc_whatsnew_sample.html"), encoding="utf-8").read()


def fresh_db():
    return DB(os.path.join(tempfile.mkdtemp(), "v48.db"))



def _no_prebuilt():
    raise OSError("prebuilt pipeline disabled in this test")


class TestSchemeBrowsing(unittest.TestCase):
    def setUp(self):
        self.db = fresh_db()
        seva.seed(self.db)

    def test_migration_adds_category_and_priority(self):
        s = self.db.one("SELECT category, priority FROM schemes WHERE slug='pm-kisan'")
        self.assertEqual(s["category"], "agriculture")
        self.assertEqual(s["priority"], 10)

    def test_migration_014_points_apply_buttons_at_verified_pages(self):
        """v5.0: apply buttons open the verified direct application pages where one could be confirmed."""
        s = self.db.one("SELECT link FROM schemes WHERE slug='eshram'")
        self.assertEqual(s["link"], "https://register.eshram.gov.in/")
        s = self.db.one("SELECT link FROM schemes WHERE slug='udyam'")
        self.assertEqual(s["link"], "https://udyamregistration.gov.in/UdyamRegistration.aspx")

    def test_state_scheme_loader_idempotent_and_apply_mode(self):
        """v5.1: curated per-state JSON files upsert into schemes on boot, idempotently.
        Offline schemes carry apply_mode='offline' + process text so the UI never fakes a link."""
        seva.seed_state_schemes(self.db)  # seed() already ran it; a second run must not duplicate
        rows = self.db.all("SELECT slug FROM schemes WHERE state='Maharashtra'")
        slugs = [r["slug"] for r in rows]
        self.assertIn("mh-ladki-bahin", slugs)
        self.assertEqual(len(slugs), len(set(slugs)))
        lb = self.db.one("SELECT apply_mode, link, last_verified FROM schemes WHERE slug='mh-ladki-bahin'")
        self.assertEqual(lb["apply_mode"], "online")
        self.assertEqual(lb["link"], "https://ladakibahin.maharashtra.gov.in/")
        self.assertEqual(lb["last_verified"], "2026-11-29")
        import tempfile, json as _json, os as _os
        with tempfile.TemporaryDirectory() as td:
            with open(_os.path.join(td, "t.json"), "w", encoding="utf-8") as fh:
                _json.dump({"state": "Testland", "schemes": [{"slug": "t-off", "name": "Offline Scheme",
                            "apply_mode": "offline", "apply_process": "Apply at the block office.",
                            "state": "Testland", "category": "welfare", "priority": 1,
                            "verified_on": "2026-11-29"}]}, fh)
            seva.seed_state_schemes(self.db, folder=td)
        off = self.db.one("SELECT apply_mode, apply_process, category FROM schemes WHERE slug='t-off'")
        self.assertEqual((off["apply_mode"], off["apply_process"], off["category"]),
                         ("offline", "Apply at the block office.", "welfare"))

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

    def test_parse_sarkariresult(self):
        h = open(os.path.join(os.path.dirname(__file__), "sarkariresult_sample.html"), encoding="utf-8").read()
        items = sevjobs.parse_sarkariresult(h)
        self.assertGreaterEqual(len(items), 20)
        a = items[0]
        self.assertEqual(a["title"], "UP Ayodhya ECCE Educator Online Form 2026")
        self.assertEqual(a["last_date"], "2026-12-04")  # DD/MM/YYYY converted, never fabricated
        self.assertTrue(a["link"].startswith("https://www.sarkariresult.com/"))
        self.assertEqual(a["source"], sevjobs.SR_NAME)
        self.assertEqual(sevjobs.parse_sarkariresult(""), [])
        self.assertEqual(sevjobs.parse_sarkariresult("<p>garbage</p>"), [])

    def test_parse_freejobalert(self):
        h = open(os.path.join(os.path.dirname(__file__), "freejobalert_sample.html"), encoding="utf-8").read()
        items = sevjobs.parse_freejobalert(h)
        self.assertGreaterEqual(len(items), 20)
        a = items[0]
        self.assertEqual(a["org"], "UGB")
        self.assertIn("Concurrent Auditor", a["title"])
        self.assertEqual(a["last_date"], "2026-12-15")   # DD-MM-YYYY converted
        self.assertEqual(a["issued"], "2026-11-27")
        self.assertTrue(a["link"].startswith("https://www.freejobalert.com/articles/"))
        self.assertEqual(a["source"], sevjobs.FJA_NAME)
        self.assertEqual(sevjobs.parse_freejobalert(""), [])

    def test_parse_garbage_is_empty_not_crash(self):
        self.assertEqual(sevjobs.parse_alljobs("<html><body>no table</body></html>"), [])
        self.assertEqual(sevjobs.parse_alljobs(""), [])

    def test_parse_upsc_whatsnew(self):
        items = sevjobs.parse_upsc_whatsnew(UFIX)
        self.assertEqual(len(items), 2)  # dup removed; nav and non-notice links skipped
        n = items[0]
        self.assertEqual(n["title"], "Notification: Civil Services (Preliminary) Examination, 2026")
        self.assertEqual(n["link"], "https://upsc.gov.in/sites/default/files/Notif-CSP-2026-Engl-110226.pdf")
        self.assertEqual(n["org"], "Union Public Service Commission (UPSC)")
        self.assertEqual(n["state"], "")
        self.assertEqual(n["issued"], "")          # page shows no dates - never fabricated
        self.assertEqual(n["last_date"], "")
        self.assertEqual(n["source"], sevjobs.UPSC_NAME)
        self.assertNotEqual(n["uid"], items[1]["uid"])
        self.assertEqual(sevjobs.parse_upsc_whatsnew(""), [])

    def test_partial_source_failure_stays_honest(self):
        db = fresh_db()
        orig = sevjobs._fetch_html
        orig_pre = sevjobs._load_prebuilt
        sevjobs._load_prebuilt = _no_prebuilt
        def fake(url):
            if "employmentnews" in url:
                raise IOError("down")
            return UFIX
        sevjobs._fetch_html = fake
        try:
            r = sevjobs.refresh(db, force=True)
            self.assertTrue(r["refreshed"])
            self.assertEqual(r["fetched"], 2)
            self.assertIn("employment-news", r["partial_error"])
            p = sevjobs.jobs_payload(db)
            self.assertEqual(len(p["items"]), 2)          # UPSC items served
            self.assertFalse(p["meta"]["stale"])           # one source worked: not stale
            self.assertIn("employment-news", p["meta"]["last_error"])  # but the failure is shown
            self.assertEqual(len(p["meta"]["sources"]), len(sevjobs.SOURCES))
        finally:
            sevjobs._fetch_html = orig
            sevjobs._load_prebuilt = orig_pre


class TestJobsStore(unittest.TestCase):
    def setUp(self):
        self.db = fresh_db()
        self._orig_fetch = sevjobs._fetch_html
        self._orig_pre = sevjobs._load_prebuilt
        sevjobs._fetch_html = lambda url: FIX
        sevjobs._load_prebuilt = _no_prebuilt

    def tearDown(self):
        sevjobs._fetch_html = self._orig_fetch
        sevjobs._load_prebuilt = self._orig_pre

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
        self.assertIn("Employment News", m["source"])
        self.assertIn("UPSC", m["source"])
        self.assertEqual(len(m["sources"]), len(sevjobs.SOURCES))
        by_key = {s["url"]: s for s in m["sources"]}
        self.assertEqual(m["sources"][0]["cadence"], "many times daily")  # Sarkari Result first
        self.assertEqual(by_key[sevjobs.SOURCE_URL]["cadence"], "weekly")  # Employment News
        self.assertEqual(by_key[sevjobs.SR_RESULT_URL]["cadence"], "many times daily")
        self.assertEqual(by_key[sevjobs.SR_ADMIT_URL]["cadence"], "many times daily")
        self.assertTrue(m["fetched_at"])
        self.assertFalse(m["stale"])
        self.assertEqual(m["last_error"], "")
        # sorted newest first
        self.assertEqual(p["items"][0]["issued"], "2026-11-02")

    def test_failed_fetch_serves_saved_with_stale_flag(self):
        sevjobs.refresh(self.db, force=True)
        sevjobs._fetch_html = lambda url: (_ for _ in ()).throw(IOError("down"))
        self.db.run("DELETE FROM settings WHERE key='jobs_last_ok'")  # force a refresh attempt
        self.db.run("DELETE FROM settings WHERE key='jobs_last_attempt'")
        p = sevjobs.jobs_payload(self.db, include_expired="1")
        self.assertEqual(len(p["items"]), 4)          # old data still served
        self.assertTrue(p["meta"]["stale"])           # honestly flagged
        self.assertTrue(p["meta"]["last_error"])

    def test_background_payload_never_blocks_on_network(self):
        """v5.0: the public endpoint must serve saved rows instantly and refresh behind the scenes -
        a dead upstream (employmentnews.gov.in timeout) must never hang the page."""
        import time
        sevjobs.refresh(self.db, force=True)
        self.db.run("DELETE FROM settings WHERE key='jobs_last_ok'")
        self.db.run("DELETE FROM settings WHERE key='jobs_last_attempt'")
        calls = []
        def slow(url):
            calls.append(url)
            time.sleep(0.4)   # a hanging upstream
            return FIX
        sevjobs._fetch_html = slow
        t0 = time.time()
        p = sevjobs.jobs_payload(self.db, include_expired="1", background=True)
        p2 = sevjobs.jobs_payload(self.db, include_expired="1", background=True)  # visitor #2 mid-refresh
        self.assertLess(time.time() - t0, 0.4)         # neither call waited on the network
        self.assertEqual(len(p["items"]), 4)           # saved rows served immediately
        deadline = time.time() + 5
        while time.time() < deadline and not sevjobs._get_setting(self.db, "jobs_last_ok"):
            time.sleep(0.05)
        self.assertTrue(sevjobs._get_setting(self.db, "jobs_last_ok"))  # background refresh landed
        self.assertEqual(len(calls), len(sevjobs.SOURCES))  # one refresh, not one per visitor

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


class TestJobsRefreshRoute(unittest.TestCase):
    """Regression (v5.0): the admin refresh route must sit above the citizen /api/seva/ block -
    a staff token used to get the citizen block's 401 'login' instead of reaching the route."""
    @classmethod
    def setUpClass(cls):
        import threading
        from http.server import ThreadingHTTPServer
        from app.service import Service
        from app.server import make_handler
        from app import accounts
        cls.dir = tempfile.mkdtemp()
        cls.svc = Service(DB(os.path.join(cls.dir, "j.db")), env={})
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.svc, "", 600))
        cls.port = cls.srv.server_address[1]
        cls.th = threading.Thread(target=cls.srv.serve_forever, daemon=True); cls.th.start()
        cls.cit = cls.svc.register("9333333333", "Citizen")
        cls.admin = accounts.create_admin(cls.svc.db, "Boss", "super_admin")

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def _post(self, tok=None):
        import urllib.request, urllib.error, json as _json
        req = urllib.request.Request("http://127.0.0.1:%d/api/seva/admin/jobs/refresh" % self.port, method="POST")
        if tok: req.add_header("Authorization", "Bearer " + tok)
        try:
            r = urllib.request.urlopen(req, b"{}", timeout=10)
            return r.status, _json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, {}

    def test_route_reaches_admin_check_not_citizen_401(self):
        st, _ = self._post()
        self.assertEqual(st, 403)           # admin gate, not the citizen block's 401
        st, _ = self._post(tok=self.cit["token"])
        self.assertEqual(st, 403)           # citizen token is not staff
        orig = sevjobs._fetch_html
        orig_pre = sevjobs._load_prebuilt
        sevjobs._fetch_html = lambda url: FIX
        sevjobs._load_prebuilt = _no_prebuilt
        try:
            st, r = self._post(tok=self.admin)
            self.assertEqual(st, 200)
            self.assertTrue(r.get("refreshed"))
            self.assertEqual(r.get("added"), 4)
        finally:
            sevjobs._fetch_html = orig
            sevjobs._load_prebuilt = orig_pre


if __name__ == "__main__":
    unittest.main()
