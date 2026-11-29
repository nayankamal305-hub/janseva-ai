from app.db import guard_test_database_url as _g; _g()
import os, sys, json, tempfile, unittest, threading, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from http.server import ThreadingHTTPServer
from app.db import DB
from app.service import Service
from app.server import make_handler
from app import accounts, seva, sevadmin, sevop

class Ops(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.svc = Service(DB(os.path.join(cls.dir, "a.db")), env={})
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.svc, "SUPERTOK", 600))
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    def call(self, path, method="GET", body=None, tok="SUPERTOK"):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), method=method)
        if tok: req.add_header("Authorization", "Bearer " + tok)
        data = None
        if body is not None:
            data = json.dumps(body).encode(); req.add_header("Content-Type", "application/json")
        try:
            r = urllib.request.urlopen(req, data, timeout=10); return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read().decode())
            except Exception: return e.code, {}
    def test_stats_reissue_revoke(self):
        db = self.svc.db
        st, r = self.call("/api/admin/staff", "POST", {"name": "Ravi", "role": "seva_operator"})
        self.assertEqual(st, 200); tok1 = r["token"]
        oid = [s for s in self.call("/api/admin/staff")[1]["items"] if s["name"] == "Ravi"][0]["id"]
        u = self.svc.register("9333333333", "Cit")
        cats = db.all("SELECT id FROM seva_categories LIMIT 1") if False else None
        a1 = seva.create_application(db, u, "pan", "t1"); a2 = seva.create_application(db, u, "pan", "t2")
        for a in (a1, a2):
            aid = a["id"] if isinstance(a, dict) and "id" in a else a
            seva.set_status(db, aid, "under_verification", "operator:%s" % oid, "x")
        aid2 = a2["id"] if isinstance(a2, dict) and "id" in a2 else a2
        db.run("UPDATE applications SET status='approved' WHERE id=?", (aid2,))
        st, s = self.call("/api/admin/operators")
        self.assertEqual(st, 200)
        row = [x for x in s["items"] if x["id"] == oid][0]
        self.assertEqual((row["handled"], row["done"], row["in_progress"]), (2, 1, 1))
        self.assertTrue(row["active"])
        # reissue: new token works, old one does not
        st, n = self.call("/api/admin/staff/%d/reissue" % oid, "POST", {})
        self.assertEqual(st, 200); self.assertNotEqual(n["token"], tok1)
        self.assertEqual(self.call("/api/admin/overview", tok=tok1)[0], 403)
        # operator cannot use admin endpoints
        self.assertEqual(self.call("/api/admin/operators", tok=n["token"])[0], 403)
        # revoke
        self.assertEqual(self.call("/api/admin/staff/%d/disable" % oid, "POST", {})[0], 200)
        row = [x for x in self.call("/api/admin/operators")[1]["items"] if x["id"] == oid][0]
        self.assertFalse(row["active"])
        # no token => 403
        self.assertEqual(self.call("/api/admin/operators", tok=None)[0], 403)
if __name__ == "__main__": unittest.main()
