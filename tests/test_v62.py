from app.db import guard_test_database_url as _g; _g()
import os, sys, json, tempfile, unittest, threading, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from http.server import ThreadingHTTPServer
from app.db import DB
from app.service import Service
from app.server import make_handler
from app import accounts, seva

class V62(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "a.db")), env={})
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.svc, "SUPER", 600))
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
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
        u = self.svc.register("asha@example.com", ""); tok = u["token"]
        # existing user is NOT locked out: can read profile, sees basic_complete false
        st, p = self.call("/api/seva/profile", tok=tok); self.assertEqual(st, 200); self.assertFalse(p["basic_complete"])
        # cannot create an application until details are saved
        st, r = self.call("/api/seva/applications", "POST", {"category_id": "income-certificate"}, tok)
        self.assertEqual((st, r["code"]), (422, "profile_incomplete"))
        # validation: consent, name, state, district required
        for bad in ({"name": "A", "state": "Bihar", "district": "Patna", "consent": True},
                    {"name": "Asha", "state": "", "district": "Patna", "consent": True},
                    {"name": "Asha", "state": "Bihar", "district": "", "consent": True},
                    {"name": "Asha", "state": "Bihar", "district": "Patna", "consent": False}):
            self.assertEqual(self.call("/api/seva/basic", "POST", bad, tok)[0], 422)
        self.assertEqual(self.call("/api/seva/basic", "POST", {"name": "Asha Devi", "state": "Bihar", "district": "Patna", "consent": True}, tok)[0], 200)
        self.assertTrue(self.call("/api/seva/profile", tok=tok)[1]["basic_complete"])
        self.assertTrue(self.svc.db.one("SELECT id FROM consent_records WHERE user_id=? AND scope='identity_basic'", (u["id"],)))
        st, r = self.call("/api/seva/applications", "POST", {"category_id": "income-certificate", "title": "Income cert"}, tok)
        self.assertEqual(st, 200); ref = r["ref_no"]
        # appears at once for admin and operator as unclaimed, with masked contact
        a = self.call("/api/admin/applications?view=unclaimed", tok="SUPER")[1]
        row = [x for x in a["items"] if x["ref_no"] == ref][0]
        self.assertIsNone(row["assigned_to"]); self.assertEqual(row["citizen_name"], "Asha Devi"); self.assertEqual(row["state"], "Bihar")
        self.assertNotIn("asha@example.com", json.dumps(a)); self.assertEqual(row["contact"], "a***@example.com")
        self.assertGreaterEqual(self.call("/api/admin/overview", tok="SUPER")[1]["new_unclaimed_applications"], 1)
        optok = accounts.create_admin(self.svc.db, "Op", "seva_operator")
        q = self.call("/api/op/applications?view=unclaimed", tok=optok)[1]["items"]
        qr = [x for x in q if x["ref_no"] == ref][0]
        self.assertNotIn("asha@example.com", json.dumps(q)); self.assertEqual(qr["citizen_state"], "Bihar")
        # claimed disappears from the unclaimed view
        self.call("/api/op/applications/%s/claim" % ref, "POST", {}, optok)
        self.assertNotIn(ref, [x["ref_no"] for x in self.call("/api/admin/applications?view=unclaimed", tok="SUPER")[1]["items"]])
        # operator cannot read admin list
        self.assertEqual(self.call("/api/admin/applications", tok=optok)[0], 403)

class WA(V62):
    def test_operator_wa_shown_to_citizen(self):
        st, r = self.call("/api/admin/staff", "POST", {"name": "Ravi", "role": "seva_operator", "wa_number": "98765 43210"}, "SUPER"); self.assertEqual(st, 200)
        self.assertEqual(self.call("/api/admin/staff", "POST", {"name": "Bad", "role": "seva_operator", "wa_number": "12"}, "SUPER")[0], 422)
        oid = [x for x in self.call("/api/admin/staff", tok="SUPER")[1]["items"] if x["name"] == "Ravi"][0]
        self.assertEqual(oid["wa_number"], "919876543210")
        u = self.svc.register("wa@example.com", "W"); tok = u["token"]
        self.call("/api/seva/basic", "POST", {"name": "Wa User", "state": "Bihar", "district": "Patna", "consent": True}, tok)
        ref = self.call("/api/seva/applications", "POST", {"category_id": "income-certificate"}, tok)[1]["ref_no"]
        self.assertEqual(self.call("/api/seva/applications/" + ref, tok=tok)[1]["handled_by_wa"], "")
        self.assertEqual(self.call("/api/op/applications/%s/assign" % ref, "POST", {"operator_id": oid["id"]}, "SUPER")[0], 200)
        a = self.call("/api/seva/applications/" + ref, tok=tok)[1]
        self.assertEqual((a["handled_by"], a["handled_by_wa"]), ("Ravi", "919876543210"))
        self.assertEqual(self.call("/api/admin/staff/%d/wa" % oid["id"], "POST", {"wa_number": ""}, "SUPER")[0], 200)
        self.assertEqual(self.call("/api/seva/applications/" + ref, tok=tok)[1]["handled_by_wa"], "")

class Msg(V62):
    def test_operator_message_to_citizen(self):
        u = self.svc.register("msg@example.com", "M"); tok = u["token"]
        self.call("/api/seva/basic", "POST", {"name": "Msg User", "state": "Bihar", "district": "Patna", "consent": True}, tok)
        ref = self.call("/api/seva/applications", "POST", {"category_id": "income-certificate"}, tok)[1]["ref_no"]
        o1 = accounts.create_admin(self.svc.db, "OpA", "seva_operator"); o2 = accounts.create_admin(self.svc.db, "OpB", "seva_operator")
        base = "/api/op/applications/%s/message" % ref
        self.assertEqual(self.call(base, "POST", {"body": " "}, o1)[0], 422)
        self.assertEqual(self.call(base, "POST", {"body": "Please bring your ration card photo."}, o1)[0], 200)
        self.assertEqual(self.call(base, "POST", {"body": "hello"}, o2)[0], 422)       # claimed by OpA
        self.assertEqual(self.call(base, "POST", {"body": "x"}, tok)[0], 403)           # citizen cannot use operator route
        a = self.call("/api/seva/applications/" + ref, tok=tok)[1]
        self.assertEqual([m["body"] for m in a["messages"]], ["Please bring your ration card photo."])
        self.assertEqual(a["messages"][0]["sender_name"], "OpA"); self.assertNotIn("sender_admin_id", json.dumps(a))
        n = self.call("/api/seva/notifications", tok=tok)[1]["items"]
        self.assertTrue(any(x["kind"] == "operator_message" for x in n))
        # another citizen cannot read it
        u2 = self.svc.register("other@example.com", "O")
        self.assertEqual(self.call("/api/seva/applications/" + ref, tok=u2["token"])[0], 404)
        self.assertEqual(len(self.call("/api/op/applications/" + ref, tok=o1)[1]["application"]["messages"]), 1)
if __name__ == "__main__": unittest.main()
