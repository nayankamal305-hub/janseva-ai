from app.db import guard_test_database_url as _g; _g()
import json
import os
import tempfile
import unittest

from app.db import DB
from app import sevjobs, sevscheme


class TestEduLevels(unittest.TestCase):
    def test_levels_from_listing_text(self):
        self.assertEqual(sevjobs._tag_levels("SSC MTS 10th Pass Recruitment"), "10th")
        self.assertIn("12th", sevjobs._tag_levels("10+2 Technical Entry Scheme"))
        self.assertIn("ITI", sevjobs._tag_levels("Railway ITI Apprentice"))
        self.assertIn("Diploma", sevjobs._tag_levels("Polytechnic Diploma Trainee"))
        self.assertIn("Graduate", sevjobs._tag_levels("B.Tech Graduate Engineer"))
        self.assertIn("Postgraduate", sevjobs._tag_levels("M.Sc Postgraduate Teacher"))
        self.assertEqual(sevjobs._tag_levels("General Administration Officer"), "")

    def test_finalize_adds_summary_and_empty_docs(self):
        it = sevjobs._finalize({"title": "X", "org": "Y", "state": "", "kind": "Recruitment", "last_date": "2026-01-01"})
        self.assertIn("Y", it["summary"])
        self.assertIn("All India", it["summary"])
        self.assertEqual(it["docs"], "")


class TestResultAdmitParsing(unittest.TestCase):
    HTML = ('<html><body><h2>All Results</h2><ul class="sarkari-quick-list">'
            '<li><a href="https://www.sarkariresult.com/2026/ssc-mts-result/">SSC MTS Result 2026</a></li>'
            '<li><a href="https://www.sarkariresult.com/2026/up-police-result/">Uttar Pradesh Police Constable Result</a></li>'
            '</ul></body></html>')

    def test_results(self):
        items = sevjobs.parse_sarkariresult_results(self.HTML)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["kind"], "Result")
        self.assertEqual(items[1]["state"], "Uttar Pradesh")
        self.assertTrue(all(i["link"].startswith("https://www.sarkariresult.com/") for i in items))

    def test_admit(self):
        html = self.HTML.replace("All Results", "All Admit Card")
        items = sevjobs.parse_sarkariresult_admit(html)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["kind"], "Admit Card")

    def test_shape_change_returns_empty(self):
        self.assertEqual(sevjobs.parse_sarkariresult_results("<html>nothing</html>"), [])


class TestEnrichDocuments(unittest.TestCase):
    def test_verbatim_docs_and_fallback(self):
        page = ("<html><body><h3>Documents Required</h3><ul><li>Aadhaar Card</li><li>PAN Card</li></ul>"
                "<h3>Eligibility</h3><p>10th pass from recognized board</p></body></html>")
        items = [{"kind": "Recruitment", "docs": "", "levels": "", "summary": "X",
                  "title": "Test Job", "org": "Org", "link": "https://www.sarkariresult.com/2026/x/"}]
        sevjobs.enrich_documents(items, lambda u: page)
        self.assertIn("Aadhaar Card", items[0]["docs"])
        self.assertIn("Eligibility", items[0]["summary"])
        self.assertIn("10th", items[0]["levels"])

    def test_missing_section_stays_empty(self):
        items = [{"kind": "Recruitment", "docs": "", "levels": "", "summary": "X",
                  "title": "T", "org": "O", "link": "https://www.sarkariresult.com/2026/x/"}]
        sevjobs.enrich_documents(items, lambda u: "<html>no sections</html>")
        self.assertEqual(items[0]["docs"], "")

    def test_fetch_failure_never_blocks(self):
        def boom(u):
            raise IOError("dead")
        items = [{"kind": "Recruitment", "docs": "", "levels": "", "summary": "",
                  "title": "T", "org": "O", "link": "https://www.sarkariresult.com/x/"}]
        sevjobs.enrich_documents(items, boom)
        self.assertEqual(items[0]["docs"], "")


class _DB(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = DB(os.path.join(self.tmp, "t.sqlite3"))

    def tearDown(self):
        try:
            self.db.conn.close()
        except Exception:
            pass


class TestJobsV56(_DB):
    def _seed(self):
        self.db.run("DELETE FROM gov_jobs")
        sevjobs._set_setting(self.db, "jobs_last_ok", sevjobs.now())
        sevjobs._set_setting(self.db, "jobs_last_attempt", sevjobs.now())
        sevjobs._upsert_items(self.db, [
            {"uid": "a1", "title": "SSC MTS 10th Pass", "org": "SSC", "state": "", "kind": "Recruitment",
             "last_date": "2099-01-01", "issued": "", "link": "https://x", "source": "s", "source_url": "u"},
            {"uid": "b2", "title": "UP Police Result", "org": "UPP", "state": "Uttar Pradesh", "kind": "Result",
             "last_date": "", "issued": "", "link": "https://y", "source": "s", "source_url": "u"},
            {"uid": "c3", "title": "ITI Apprentice", "org": "Rlys", "state": "", "kind": "Recruitment",
             "last_date": "2099-01-01", "issued": "", "link": "https://z", "source": "s", "source_url": "u"},
        ])

    def test_kind_and_level_filters(self):
        self._seed()
        p = sevjobs.jobs_payload(self.db, kind="result")
        self.assertEqual([i["uid"] for i in p["items"]], ["b2"])
        p = sevjobs.jobs_payload(self.db, kind="job")
        self.assertEqual(sorted(i["uid"] for i in p["items"]), ["a1", "c3"])
        p = sevjobs.jobs_payload(self.db, level="10th")
        self.assertEqual([i["uid"] for i in p["items"]], ["a1"])
        p = sevjobs.jobs_payload(self.db, level="ITI")
        self.assertEqual([i["uid"] for i in p["items"]], ["c3"])

    def test_upsert_updates_levels_docs(self):
        self._seed()
        sevjobs._upsert_items(self.db, [
            {"uid": "a1", "title": "SSC MTS 10th Pass", "org": "SSC", "state": "", "kind": "Recruitment",
             "last_date": "2099-01-01", "issued": "", "link": "https://x", "source": "s", "source_url": "u",
             "docs": "Aadhaar Card"}])
        row = self.db.one("SELECT docs FROM gov_jobs WHERE uid='a1'")
        self.assertEqual(row["docs"], "Aadhaar Card")
        self.assertEqual(self.db.one("SELECT COUNT(*) c FROM gov_jobs")["c"], 3)


class TestMySchemeServing(unittest.TestCase):
    DATA = {"fetched_at": "2026-11-29T00:00:00+00:00", "schemes": [
        {"slug": "pm-kisan", "name": "PM Kisan", "name_hi": "पीएम किसान", "min": "Ministry of Agriculture",
         "level": "Central", "state": ["All"], "cats": ["Agriculture,Rural & Environment"], "tags": ["Farmer"],
         "brief": "Income support to farmers", "benefits": "Rs 6000/year", "elig": "- Farmer", "docs": "Aadhaar",
         "apps": [{"mode": "Online", "url": "https://pmkisan.gov.in", "md": "Apply online"}], "refs": []},
        {"slug": "ujjwala", "name": "PM Ujjwala Yojana", "min": "MoPNG", "level": "Central",
         "state": ["All"], "cats": ["Health & Wellness"], "tags": ["LPG"], "brief": "LPG connections",
         "benefits": "", "elig": "", "docs": "", "apps": [], "refs": []},
        {"slug": "mh-ghar", "name": "Maharashtra Ghar Scheme", "min": "MH Govt", "level": "State",
         "state": ["Maharashtra"], "cats": [], "tags": ["Housing"], "brief": "Housing",
         "benefits": "", "elig": "", "docs": "", "apps": [], "refs": []},
    ]}

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = sevscheme.FILE
        sevscheme.FILE = os.path.join(self.tmp, "ms.json")
        with open(sevscheme.FILE, "w", encoding="utf-8") as f:
            json.dump(self.DATA, f)
        sevscheme.reset_cache()

    def tearDown(self):
        sevscheme.FILE = self.old
        sevscheme.reset_cache()

    def test_search_all_and_filters(self):
        r = sevscheme.search()
        self.assertEqual(r["total"], 3)
        self.assertEqual(r["meta"]["count"], 3)
        r = sevscheme.search(q="farmer")
        self.assertEqual(r["total"], 1)
        r = sevscheme.search(q="किसान")
        self.assertEqual(r["total"], 1)
        r = sevscheme.search(state="Maharashtra")
        self.assertEqual(r["total"], 3)  # state scheme + the two "All" ones
        r = sevscheme.search(cat="Health & Wellness")
        self.assertEqual(r["total"], 1)
        r = sevscheme.search(q="zzzz")
        self.assertEqual(r["total"], 0)

    def test_paging(self):
        r = sevscheme.search(limit=2, offset=0)
        self.assertEqual(len(r["items"]), 2)
        r2 = sevscheme.search(limit=2, offset=2)
        self.assertEqual(len(r2["items"]), 1)

    def test_detail(self):
        d = sevscheme.detail("pm-kisan")
        self.assertTrue(d["ok"])
        self.assertEqual(d["scheme"]["benefits"], "Rs 6000/year")
        self.assertEqual(d["scheme"]["url"], "https://www.myscheme.gov.in/schemes/pm-kisan")
        self.assertEqual(d["scheme"]["apps"][0]["mode"], "Online")
        self.assertFalse(sevscheme.detail("nope")["ok"])

    def test_missing_file_is_empty_not_error(self):
        sevscheme.FILE = os.path.join(self.tmp, "nope.json")
        sevscheme.reset_cache()
        r = sevscheme.search()
        self.assertTrue(r["ok"])
        self.assertEqual(r["total"], 0)


class TestStaticV56(unittest.TestCase):
    def test_ui_wiring(self):
        js = open("app/static/seva.js", encoding="utf-8").read()
        html = open("app/static/seva.html", encoding="utf-8").read()
        for token in ("renderJobTabs", "jobEdu", "jobMore", "msFetch", "msOpen", "/api/seva/myscheme",
                      "jobs.docsSee", "EDU_LEVELS"):
            self.assertIn(token, js, token)
        for token in ('id="jobTabs"', 'id="jobEdu"', 'id="jobMore"', 'id="msQ"', 'id="msGrid"', 'id="msMore"'):
            self.assertIn(token, html, token)

    def test_i18n_keys_all_langs(self):
        i18n = open("app/static/seva-i18n.js", encoding="utf-8").read()
        for key in ('"jobs.tabJobs"', '"jobs.tabResults"', '"jobs.tabAdmit"', '"jobs.docsSee"',
                    '"ms.details"', '"ms.benefits"', '"ms.elig"', '"ms.docs"', '"ms.apply"', '"ms.official"'):
            self.assertEqual(i18n.count(key), 8, key)


if __name__ == "__main__":
    unittest.main()
