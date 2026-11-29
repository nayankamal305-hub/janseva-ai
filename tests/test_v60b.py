from app.db import guard_test_database_url as _g; _g()
import os, sys, json, tempfile, unittest, threading, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from http.server import ThreadingHTTPServer
from app.db import DB
from app.service import Service
from app.server import make_handler
from app import accounts, seva

class Q(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "a.db")), env={})
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.svc, "SUPER", 600))
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        db = cls.svc.db
        cls.t1 = accounts.create_admin(db, "Op1", "seva_operator"); cls.t2 = accounts.create_admin(db, "Op2", "seva_operator", "Bihar")
        cls.id1 = db.one("SELECT id FROM admin_users WHERE name='Op1'")["id"]; cls.id2 = db.one("SELECT id FROM admin_users WHERE name='Op2'")["id"]
        u = cls.svc.register("9444444444", "C")
        cls.refs = [seva.create_application(db, u, "income-certificate", "x%d" % i)["ref_no"] for i in range(3)]
        db.run("INSERT INTO citizen_profiles(user_id,state) VALUES(?,?)", (u["id"], "Kerala"))
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    def call(self, path, method="GET", body=None, tok=None):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), method=method)
        if tok: req.add_header("Authorization", "Bearer " + tok)
        data = None
        if body is not None: data = json.dumps(body).encode(); req.add_header("Content-Type", "application/json")
        try:
            r = urllib.request.urlopen(req, data, timeout=10); return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read().decode())
            except Exception: return e.code, {}
    def test_flow(self):
        r0 = self.refs[0]; base = "/api/op/applications/%s/" % r0
        self.assertEqual(self.call(base + "claim", "POST", {}, self.t1)[0], 200)
        self.assertEqual(self.call(base + "claim", "POST", {}, self.t2)[0], 409)          # second operator loses
        self.assertEqual(self.call(base + "status", "POST", {"status": "documents_received"}, self.t2)[0], 422)  # cannot act on it
        self.assertEqual(self.call(base + "status", "POST", {"status": "documents_received"}, self.t1)[0], 200)
        mine = self.call("/api/op/applications?view=mine", tok=self.t1)[1]["items"]
        self.assertEqual([x["ref_no"] for x in mine], [r0])
        un = [x["ref_no"] for x in self.call("/api/op/applications?view=unclaimed", tok=self.t1)[1]["items"]]
        self.assertNotIn(r0, un); self.assertIn(self.refs[1], un)
        # state scope: Op2 is scoped to Bihar, the Kerala citizen's applications are hidden for them
        self.assertEqual(self.call("/api/op/applications", tok=self.t2)[1]["items"], [])
        # status change auto-claims an unclaimed application
        r1 = self.refs[1]
        self.assertEqual(self.call("/api/op/applications/%s/status" % r1, "POST", {"status": "documents_pending"}, self.t1)[0], 200)
        self.assertEqual(self.svc.db.one("SELECT assigned_to FROM applications WHERE ref_no=?", (r1,))["assigned_to"], self.id1)
        # release: other operator cannot, owner can
        self.assertEqual(self.call(base + "release", "POST", {}, self.t2)[0], 409)
        self.assertEqual(self.call(base + "release", "POST", {}, self.t1)[0], 200)
        # assign: operators cannot, super can; revoked/unknown rejected
        self.assertEqual(self.call(base + "assign", "POST", {"operator_id": self.id2}, self.t1)[0], 403)
        self.assertEqual(self.call(base + "assign", "POST", {"operator_id": self.id2}, "SUPER")[0], 200)
        self.assertEqual(self.call(base + "assign", "POST", {"operator_id": 9999}, "SUPER")[0], 422)
        # counts show up in admin Operators stats
        st = self.call("/api/admin/operators", tok="SUPER")[1]["items"]
        self.assertGreaterEqual([x for x in st if x["id"] == self.id1][0]["handled"], 2)
        self.assertEqual(self.call(base + "claim", "POST", {}, None)[0], 403)

class Citizen(unittest.TestCase):
    def test_citizen_sees_helper_name_not_ids(self):
        db = Service(DB(os.path.join(tempfile.mkdtemp(), "c.db")), env={}).db
        accounts.create_admin(db, "Ravi Cafe", "seva_operator")
        oid = db.one("SELECT id FROM admin_users")["id"]
        db.run("INSERT INTO users(phone,name,token,created_at) VALUES('9555555555','C','t','2026-01-01')")
        u = db.one("SELECT * FROM users")
        r = seva.create_application(db, u, "income-certificate", "x")
        from app import sevop
        sevop.claim(db, r["ref_no"], {"id": oid, "name": "Ravi Cafe"})
        a = seva.get_application(db, r["ref_no"], u["id"])
        self.assertEqual(a["handled_by"], "Ravi Cafe")
        self.assertNotIn("assigned_to", a)
        self.assertTrue(all("actor" not in h for h in a["history"]))
        b = seva.get_application(db, r["ref_no"])   # operator view keeps ids
        self.assertEqual(b["assigned_to"], oid)

class WaButtons(unittest.TestCase):
    def test_wa_buttons_present_no_phone_unmask(self):
        import pathlib
        d = pathlib.Path("app/static/seva-dash.js").read_text(); o = pathlib.Path("app/static/seva-op.js").read_text()
        self.assertIn("wa.me/?text=", d); self.assertIn("cpMsg", o)
        self.assertNotIn("wa.me", o)   # operators never get a click-to-chat on a citizen number
if __name__ == "__main__": unittest.main()
