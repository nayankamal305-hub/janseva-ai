"""Seva Setu India - Phase 5: operator console backend.
Operators are existing admin_users with the seva.operate permission (super_admin or seva_operator role).
Document access is consent-gated: an operator can open a citizen's document ONLY when the citizen
has granted operator_document_access consent for that specific application and not revoked it.
Every operator document view is logged with the consent id used.
Official statuses still pass through seva.set_status's verified-acknowledgement guard, and a
submission can be marked verified only when it carries a real acknowledgement number."""
from .db import now
from . import seva, sevdoc

def _mask(phone):
    p = (phone or "").strip()
    if "@" in p:
        n, _, dom = p.partition("@")
        return (n[:1] + "***@" + dom) if n else p
    return ("*" * 6 + p[-4:]) if len(p) >= 10 else p

def queue(db, status=None, admin=None, view="all"):
    """view: mine | unclaimed | all. An operator with a state scope sees applications from that
    state, plus those whose citizen has not stated a state (never hide work by guessing)."""
    admin = admin or {}
    q = """SELECT a.ref_no, a.category_id, a.title, a.status, a.created_at, a.updated_at, a.assigned_to, a.assigned_at,
                  u.name AS citizen_name, u.phone AS citizen_phone, cp.state AS citizen_state, cp.district AS citizen_district, ad.name AS assigned_name
           FROM applications a JOIN users u ON u.id=a.user_id
           LEFT JOIN citizen_profiles cp ON cp.user_id=a.user_id
           LEFT JOIN admin_users ad ON ad.id=a.assigned_to WHERE 1=1"""
    args = []
    if status:
        q += " AND a.status=?"; args.append(status)
    if view == "mine":
        q += " AND a.assigned_to=?"; args.append(admin.get("id"))
    elif view == "unclaimed":
        q += " AND a.assigned_to IS NULL"
    q += " ORDER BY a.updated_at DESC LIMIT 400"
    rows = db.all(q, tuple(args))
    sc = (admin.get("scope_state") or "").strip().lower()
    out = []
    for r in rows:
        if sc and view != "mine" and (r.get("citizen_state") or "").strip().lower() not in ("", sc): continue
        r["citizen_phone"] = _mask(r["citizen_phone"])
        r["mine"] = r["assigned_to"] is not None and r["assigned_to"] == admin.get("id")
        if r["assigned_to"] == 0 and not r.get("assigned_name"): r["assigned_name"] = "Super admin"
        out.append(r)
    return out[:200]


def _who(admin): return "operator:%s" % admin["id"]


def claim(db, ref, admin):
    a = db.one("SELECT id,status,assigned_to FROM applications WHERE ref_no=?", (ref,))
    if not a: return {"ok": False, "error": "not found"}
    if a["assigned_to"] is not None and a["assigned_to"] != admin["id"]:
        return {"ok": False, "error": "already claimed by another operator"}
    if a["assigned_to"] == admin["id"]: return {"ok": True, "already": True}
    # compare-and-set so two operators clicking together cannot both win
    db.run("UPDATE applications SET assigned_to=?, assigned_at=? WHERE id=? AND assigned_to IS NULL", (admin["id"], now(), a["id"]))
    cur = db.one("SELECT assigned_to FROM applications WHERE id=?", (a["id"],))
    if cur["assigned_to"] != admin["id"]: return {"ok": False, "error": "already claimed by another operator"}
    db.run("INSERT INTO application_status_history(application_id,status,note,actor,ts) VALUES(?,?,?,?,?)",
           (a["id"], a["status"], "claimed by %s" % (admin.get("name") or admin["id"]), _who(admin), now()))
    db.audit(_who(admin), "application_claimed", ref)
    return {"ok": True}


def release(db, ref, admin, is_super=False):
    a = db.one("SELECT id,status,assigned_to FROM applications WHERE ref_no=?", (ref,))
    if not a: return {"ok": False, "error": "not found"}
    if a["assigned_to"] is None: return {"ok": True}
    if a["assigned_to"] != admin["id"] and not is_super: return {"ok": False, "error": "claimed by another operator"}
    db.run("UPDATE applications SET assigned_to=NULL, assigned_at=NULL WHERE id=?", (a["id"],))
    db.run("INSERT INTO application_status_history(application_id,status,note,actor,ts) VALUES(?,?,?,?,?)",
           (a["id"], a["status"], "released", _who(admin), now()))
    db.audit(_who(admin), "application_released", ref)
    return {"ok": True}


def assign(db, ref, op_id, admin):
    """Super admin only (checked by the caller). op_id None = unassign."""
    a = db.one("SELECT id,status FROM applications WHERE ref_no=?", (ref,))
    if not a: return {"ok": False, "error": "not found"}
    if op_id is None:
        db.run("UPDATE applications SET assigned_to=NULL, assigned_at=NULL WHERE id=?", (a["id"],))
        db.audit("admin:%s" % (admin.get("name") or admin.get("id")), "application_unassigned", ref); return {"ok": True}
    o = db.one("SELECT id,name,role FROM admin_users WHERE id=? AND token IS NOT NULL", (int(op_id),))
    if not o or o["role"] == "super_admin": return {"ok": False, "error": "unknown or revoked operator"}
    db.run("UPDATE applications SET assigned_to=?, assigned_at=? WHERE id=?", (o["id"], now(), a["id"]))
    db.run("INSERT INTO application_status_history(application_id,status,note,actor,ts) VALUES(?,?,?,?,?)",
           (a["id"], a["status"], "assigned to %s by admin" % o["name"], "operator:%s" % o["id"], now()))
    db.audit("admin:%s" % (admin.get("name") or admin.get("id")), "application_assigned", "%s -> %s" % (ref, o["name"]))
    return {"ok": True, "assigned_to": o["id"], "name": o["name"]}


def detail(db, ref):
    a = seva.get_application(db, ref)
    if not a: return None
    u = db.one("SELECT id,name,phone FROM users WHERE id=?", (a["user_id"],))
    if a.get("assigned_to") is not None:
        o = db.one("SELECT name FROM admin_users WHERE id=?", (a["assigned_to"],))
        a["assigned_name"] = o["name"] if o else "Super admin"
    p = seva.get_profile(db, a["user_id"]) or {}
    cons = db.one("""SELECT id,granted,revoked_at,ts FROM consent_records
                     WHERE user_id=? AND application_id=? AND scope='operator_document_access'
                     ORDER BY id DESC LIMIT 1""", (a["user_id"], a["id"]))
    docs = db.all("""SELECT ad.document_id, ad.label, ad.status, d.filename, d.kind, d.mime, d.size
                     FROM application_documents ad JOIN seva_documents d ON d.id=ad.document_id
                     WHERE ad.application_id=? AND d.deleted=0""", (a["id"],))
    a["messages"] = messages_for(db, a["id"])
    return {"application": a, "citizen": {"name": u["name"] if u else "", "phone": _mask(u["phone"] if u else ""),
            "state": p.get("state"), "district": p.get("district"), "preferred_lang": p.get("preferred_lang")},
            "documents": docs, "consent": cons, "statuses": seva.STATUSES}

def _notify(db, user_id, app_id, kind, body):
    db.run("INSERT INTO user_notifications(user_id,application_id,kind,channel,body,status,ts) VALUES(?,?,?,?,'inapp',?,?)",
           (user_id, app_id, kind, body, 'sent', now()))

def advance(db, ref, status, note, admin):
    a = db.one("SELECT * FROM applications WHERE ref_no=?", (ref,))
    if not a: return {"ok": False, "error": "not found"}
    if a.get("assigned_to") is not None and a["assigned_to"] != admin["id"] and admin.get("role") != "super_admin":
        return {"ok": False, "error": "claimed by another operator"}
    if a.get("assigned_to") is None: claim(db, ref, admin)
    r = seva.set_status(db, a["id"], status, "operator:%s" % admin["id"], note or "")
    if r.get("ok"):
        _notify(db, a["user_id"], a["id"], "status_update", "%s: %s" % (ref, status))
    return r

def record_submission(db, ref, portal, method, ack_no, receipt_url, verified, admin):
    a = db.one("SELECT * FROM applications WHERE ref_no=?", (ref,))
    if not a: return {"ok": False, "error": "not found"}
    ack = (ack_no or "").strip()
    # Honesty: only a real acknowledgement number can be called verified. Anything else stays unverified.
    v = 1 if (verified and ack) else 0
    sid = seva.add_submission(db, a["id"], (portal or "").strip()[:120], (method or "guided")[:40], ack[:120],
                              "operator:%s" % admin["id"], receipt_url=(receipt_url or "").strip()[:300], verified=v)
    _notify(db, a["user_id"], a["id"], "submission_recorded", "%s: submission on %s%s" % (ref, portal, " (verified ack)" if v else ""))
    return {"ok": True, "id": sid, "verified": v}

def send_message(db, ref, body, admin):
    a = db.one("SELECT * FROM applications WHERE ref_no=?", (ref,))
    if not a: return {"ok": False, "error": "not found"}
    body = (body or "").strip()[:600]
    if len(body) < 2: return {"ok": False, "error": "Write a message first."}
    if a.get("assigned_to") is not None and a["assigned_to"] != admin["id"] and admin.get("role") != "super_admin":
        return {"ok": False, "error": "claimed by another operator"}
    if a.get("assigned_to") is None: claim(db, ref, admin)
    nm = admin.get("name") or "Helper"
    mid = db.run("INSERT INTO application_messages(application_id,sender_admin_id,sender_name,body,ts) VALUES(?,?,?,?,?)", (a["id"], admin["id"], nm, body, now()))
    _notify(db, a["user_id"], a["id"], "operator_message", "%s: new message from %s" % (ref, nm))
    db.audit("operator:%s" % admin["id"], "message_sent", ref)
    return {"ok": True, "id": mid}

def messages_for(db, app_id):
    return db.all("SELECT id,sender_name,body,ts FROM application_messages WHERE application_id=? ORDER BY id", (app_id,))

def request_docs(db, ref, admin):
    a = db.one("SELECT * FROM applications WHERE ref_no=?", (ref,))
    if not a: return {"ok": False, "error": "not found"}
    _notify(db, a["user_id"], a["id"], "consent_request",
            "%s: operator requests your consent to view the documents attached to this application" % ref)
    db.audit("operator:%s" % admin["id"], "consent_requested", ref)
    return {"ok": True}

def active_consent(db, user_id, app_id):
    return db.one("""SELECT id FROM consent_records
                     WHERE user_id=? AND application_id=? AND scope='operator_document_access'
                     AND granted=1 AND revoked_at IS NULL ORDER BY id DESC LIMIT 1""", (user_id, app_id))

def doc_file_with_consent(db, env, uploads_root, doc_id, ref, admin):
    a = db.one("SELECT * FROM applications WHERE ref_no=?", (ref,))
    if not a: return None, "not found"
    if not db.one("SELECT id FROM application_documents WHERE application_id=? AND document_id=?", (a["id"], doc_id)):
        return None, "document not attached to this application"
    cons = active_consent(db, a["user_id"], a["id"])
    if not cons: return None, "citizen has not consented to operator document access for this application"
    row = db.one("SELECT * FROM seva_documents WHERE id=? AND deleted=0", (doc_id,))
    if not row: return None, "not found"
    got = sevdoc.read_document(db, env, uploads_root, row, "operator:%s" % admin["id"], consent_id=cons["id"])
    if not got: return None, "file missing"
    db.audit("operator:%s" % admin["id"], "document_view_consented", "%s doc %s" % (ref, doc_id))
    return got, None

def notifications_for(db, user_id):
    return db.all("SELECT id,application_id,kind,body,status,ts FROM user_notifications WHERE user_id=? ORDER BY id DESC LIMIT 50", (user_id,))

def revoke_consent(db, consent_id, user_id):
    c = db.one("SELECT * FROM consent_records WHERE id=? AND user_id=?", (consent_id, user_id))
    if not c or c["revoked_at"]: return False
    db.run("UPDATE consent_records SET revoked_at=? WHERE id=?", (now(), consent_id))
    db.audit("citizen:%s" % user_id, "consent_revoked", c["scope"])
    return True
