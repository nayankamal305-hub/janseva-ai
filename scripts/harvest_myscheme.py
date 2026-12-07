#!/usr/bin/env python3
"""Harvest the full myScheme catalog into data/myscheme-full.json.

Source: myscheme.gov.in's own public endpoints - the same calls its website makes:
- list:  GET api.myscheme.gov.in/search/v6/schemes (public client key from the site's JS)
- hi:    POST api.myscheme.gov.in/schemes/v6/public/schemes (bulk summary by slugs)
- depth: GET www.myscheme.gov.in/api/apisetu/schemes?slug=... (+ /{id}/documents)

Facts only; every record links out to the official scheme page. A failed run never
overwrites good data: with zero schemes the existing file stays untouched.

Runs in GitHub Actions (the API blocks some datacenter IPs; the browser-based
harvest is the fallback - see docs/myscheme-harvest.md)."""
import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "myscheme-full.json")
API_KEY = "tYTy5eEhlu9rFjyxuCr7ra7ACp4dv1RH8gWuHTDc"  # public key from the site's own JS bundle
SEARCH = "https://api.myscheme.gov.in/search/v6/schemes?lang=en&q=%%5B%%5D&keyword=&sort=schemename-asc&from=%d&size=100"
BULK = "https://api.myscheme.gov.in/schemes/v6/public/schemes"
DETAIL = "https://www.myscheme.gov.in/api/apisetu/schemes?slug=%s&lang=en"
DOCS = "https://www.myscheme.gov.in/api/apisetu/schemes/%s/documents?lang=en"
UA = "SevaSetuIndia/1.0 (+https://sevasetu-india.onrender.com)"


def _get(url, headers=None, data=None):
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h, data=data)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _api(url):
    return _get(url, {"x-api-key": API_KEY})


def list_schemes():
    items, from_, total = [], 0, 1
    while from_ < total:
        j = _api(SEARCH % from_)
        hits = j["data"]["hits"]
        total = hits["page"]["total"]
        for it in hits["items"]:
            f = it.get("fields") or {}
            if f.get("slug"):
                items.append({
                    "slug": f["slug"], "state": f.get("beneficiaryState") or [],
                    "level": f.get("level") or "", "cats": f.get("schemeCategory") or [],
                    "min": f.get("nodalMinistryName") or "", "tags": f.get("tags") or [],
                    "close": f.get("schemeCloseDate"), "brief": f.get("briefDescription") or "",
                })
        from_ += 100
        time.sleep(0.15)
    seen, out = set(), []
    for it in items:
        if it["slug"] not in seen:
            seen.add(it["slug"])
            out.append(it)
    return out


def hindi_names(slugs):
    hi = {}
    for i in range(0, len(slugs), 200):
        try:
            j = _api(BULK, data=json.dumps(slugs[i:i + 200]).encode())
            for doc in j.get("data") or []:
                if doc and doc.get("slug"):
                    d = doc.get("hi") or {}
                    hi[doc["slug"]] = {
                        "name": (d.get("basicDetails") or {}).get("schemeName") or "",
                        "brief": (d.get("schemeContent") or {}).get("briefDescription") or "",
                    }
        except Exception:
            pass
        time.sleep(0.15)
    return hi


def _label(v):
    return (v.get("label") if isinstance(v, dict) else v) or ""


def detail(it, hi):
    j = _get(DETAIL % urllib.parse.quote(it["slug"]))
    d = j.get("data")
    if isinstance(d, list):
        d = d[0] if d else {}
    en = (d or {}).get("en") or {}
    bd, sc, ec = en.get("basicDetails") or {}, en.get("schemeContent") or {}, en.get("eligibilityCriteria") or {}
    rec = {
        "slug": it["slug"], "id": d.get("_id") or "",
        "name": bd.get("schemeName") or "", "short": bd.get("schemeShortTitle") or "",
        "min": _label(bd.get("nodalMinistryName")) or it["min"],
        "dept": _label(bd.get("nodalDepartmentName")),
        "level": bd.get("level") or it["level"], "state": it["state"],
        "cats": bd.get("schemeCategory") or it["cats"], "tags": bd.get("tags") or it["tags"],
        "open": bd.get("schemeOpenDate"), "close": bd.get("schemeCloseDate") or it["close"],
        "brief": sc.get("briefDescription") or it["brief"],
        "detailed": (sc.get("detailedDescription_md") or "")[:1200],
        "benefits": sc.get("benefits_md") or "",
        "elig": ec.get("eligibilityDescription_md") or "",
        "apps": [{"mode": a.get("mode") or "", "url": a.get("url") or "", "md": a.get("process_md") or ""}
                 for a in (en.get("applicationProcess") or [])],
        "refs": [{"t": r.get("title") or "", "u": r.get("url") or ""}
                 for r in (sc.get("references") or []) if r.get("url")],
        "docs": "",
    }
    if rec["id"]:
        try:
            j2 = _get(DOCS % rec["id"])
            dd = j2.get("data")
            if isinstance(dd, list):
                dd = dd[0] if dd else {}
            en2 = (dd or {}).get("en") or {}
            rec["docs"] = en2.get("documentsRequired_md") or _nodes_text(en2.get("documents_required"))
        except Exception:
            pass
    h = hi.get(it["slug"]) or {}
    rec["name_hi"], rec["brief_hi"] = h.get("name", ""), h.get("brief", "")
    return rec


def _nodes_text(nodes):
    """Flatten the rich-text node list some records return instead of *_md."""
    out = []
    def walk(n):
        if isinstance(n, dict):
            t = n.get("text")
            if t:
                out.append(t)
            for c in n.get("children") or []:
                walk(c)
        elif isinstance(n, list):
            for c in n:
                walk(c)
    walk(nodes or [])
    return "\n".join(x.strip() for x in out if x and x.strip())


def main():
    limit = int(os.environ.get("HARVEST_MAX", "0") or "0")
    items = list_schemes()
    if limit:
        items = items[:limit]
    if not items:
        print("no schemes listed; keeping existing file")
        return 1 if not os.path.exists(OUT) else 0
    hi = hindi_names([it["slug"] for it in items])
    out, fails = [], []
    budget = float(os.environ.get("HARVEST_BUDGET_MIN", "45")) * 60
    started = time.time()
    for i, it in enumerate(items):
        if time.time() - started > budget:
            print("time budget reached at %d/%d; merging with existing file" % (i, len(items)), flush=True)
            break
        try:
            out.append(detail(it, hi))
        except Exception as e:
            fails.append("%s: %s" % (it["slug"], type(e).__name__))
        if i % 100 == 99:
            print("detail %d/%d, fails %d" % (i + 1, len(items), len(fails)), flush=True)
        time.sleep(0.12)
    if not out:
        print("no scheme details fetched; keeping existing file. fails:", fails[:10])
        return 1 if not os.path.exists(OUT) else 0
    if len(out) < len(items) and os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding="utf-8")).get("schemes") or []
            have = {r["slug"] for r in out}
            out += [r for r in old if r.get("slug") and r["slug"] not in have]
        except Exception as e:
            print("could not merge old file:", type(e).__name__)
    payload = {
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "pipeline": "github-actions",
        "source": "myScheme (myscheme.gov.in), Govt of India",
        "schemes": out,
        "errors": fails[:50],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote %d schemes to %s; fails %d" % (len(out), OUT, len(fails)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
