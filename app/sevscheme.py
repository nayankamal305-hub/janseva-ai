"""MyScheme full-depth catalog for the Seva Setu landing.

Data: data/myscheme-full.json, harvested from myscheme.gov.in's own public endpoints
(the same calls its website makes). Facts only, and every record links out to the
official scheme page. The file is refreshed by scripts/harvest_myscheme.py (GitHub
Actions) and bundled with the deploy; serving is read-only from an in-memory cache,
so the public endpoint never touches the network or blocks.
"""
import json
import os
import threading

FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "myscheme-full.json")
SITE = "https://www.myscheme.gov.in"

_lock = threading.Lock()
_cache = {"items": None, "by_slug": None, "fetched_at": ""}


def _load():
    if _cache["items"] is not None:
        return
    with _lock:
        if _cache["items"] is not None:
            return
        try:
            with open(FILE, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
        items = data.get("schemes") if isinstance(data, dict) else data
        if not isinstance(items, list):
            items = []
        clean = []
        for s in items:
            if isinstance(s, dict) and s.get("slug") and s.get("name"):
                clean.append(s)
        _cache["items"] = clean
        _cache["by_slug"] = {s["slug"]: s for s in clean}
        _cache["fetched_at"] = data.get("fetched_at", "") if isinstance(data, dict) else ""


def reset_cache():
    with _lock:
        _cache["items"] = None
        _cache["by_slug"] = None
        _cache["fetched_at"] = ""


def page_url(slug):
    return SITE + "/schemes/" + slug


def _card(s):
    return {
        "slug": s["slug"],
        "name": s.get("name", ""),
        "name_hi": s.get("name_hi", ""),
        "short": s.get("short", ""),
        "ministry": s.get("min", ""),
        "level": s.get("level", ""),
        "state": s.get("state", []),
        "cats": s.get("cats", []),
        "tags": s.get("tags", []),
        "close": s.get("close") or "",
        "brief": s.get("brief", ""),
        "brief_hi": s.get("brief_hi", ""),
        "url": page_url(s["slug"]),
    }


def search(q="", state="", cat="", offset=0, limit=20):
    _load()
    q = (q or "").strip().lower()
    state = (state or "").strip()
    cat = (cat or "").strip()
    items = _cache["items"]
    out = []
    for s in items:
        if state:
            st = [x.lower() for x in (s.get("state") or [])]
            if "all" not in st and state.lower() not in st:
                continue
        if cat and cat not in (s.get("cats") or []):
            continue
        if q:
            hay = " ".join([
                s.get("name", ""), s.get("name_hi", ""), s.get("short", ""),
                s.get("min", ""), " ".join(s.get("tags") or []), " ".join(s.get("cats") or []),
                s.get("brief", ""),
            ]).lower()
            if not all(w in hay for w in q.split()):
                continue
        out.append(_card(s))
    try:
        offset = max(0, int(offset))
        limit = max(1, min(50, int(limit)))
    except (TypeError, ValueError):
        offset, limit = 0, 20
    return {
        "ok": True,
        "total": len(out),
        "offset": offset,
        "items": out[offset:offset + limit],
        "meta": {
            "count": len(items),
            "source": "myScheme (myscheme.gov.in), Govt of India",
            "source_url": SITE,
            "fetched_at": _cache["fetched_at"],
        },
    }


def detail(slug):
    _load()
    s = (_cache["by_slug"] or {}).get((slug or "").strip().lower())
    if not s:
        return {"ok": False, "error": "not found"}
    d = _card(s)
    d.update({
        "dept": s.get("dept", ""),
        "tags": s.get("tags", []),
        "open": s.get("open") or "",
        "detailed": s.get("detailed", ""),
        "benefits": s.get("benefits", ""),
        "elig": s.get("elig", ""),
        "apps": s.get("apps", []),
        "refs": s.get("refs", []),
        "docs": s.get("docs", ""),
    })
    return {"ok": True, "scheme": d}


# ---- v5.8: important schemes per state (from the same MyScheme data; nothing invented) ----
# "Important" is OUR ranking, not an official one: data completeness (benefits, eligibility,
# documents, application steps, Hindi name) plus a small boost for everyday-benefit words.
# Central list = well-known national schemes, kept only when they exist in the harvested data.
CENTRAL_SLUGS = ["pm-kisan", "pmay-u", "pmuy", "pmmy", "pmjdy", "pmsby", "pmjjby", "apy",
                 "pmegp", "mgnrega", "pmfby", "pm-svanidhi", "pmmvy"]
_BOOST = ("scholarship", "pension", "kisan", "farmer", "ladli", "ladki", "women", "girl", "health",
          "insurance", "housing", "awas", "student", "free", "loan", "widow", "old age", "disab")


def _score(s):
    sc = 0
    for k, w in (("benefits", 3), ("elig", 3), ("docs", 2), ("name_hi", 1), ("brief", 1)):
        if s.get(k):
            sc += w
    if len(s.get("apps") or []) > 0:
        sc += 2
    txt = (s.get("name", "") + " " + " ".join(s.get("tags") or [])).lower()
    sc += min(3, sum(1 for b in _BOOST if b in txt))
    return sc


def _open_now(s, today):
    c = s.get("close") or ""
    return (not c) or c >= today


def top(state="", n=8, today=""):
    _load()
    import datetime
    today = today or datetime.date.today().isoformat()
    state = (state or "").strip()
    items = _cache["items"]
    mine = []
    if state:
        for s in items:
            if state in (s.get("state") or []) and _open_now(s, today):
                mine.append(s)
        mine.sort(key=lambda s: (-_score(s), s.get("name", "")))
        picked, per, rest = [], {}, []
        for s_ in mine:  # variety: at most 2 per category in the first picks
            c0 = (s_.get("cats") or [""])[0]
            if per.get(c0, 0) < 2:
                per[c0] = per.get(c0, 0) + 1
                picked.append(s_)
            else:
                rest.append(s_)
        mine = picked + rest
    by = _cache["by_slug"] or {}
    central = [by[k] for k in CENTRAL_SLUGS if k in by]
    return {
        "ok": True,
        "state": state,
        "state_total": len(mine) if state else 0,
        "state_items": [_card(s) for s in mine[:max(1, min(20, int(n)))]],
        "central_items": [_card(s) for s in central],
        "meta": {"source": "myScheme (myscheme.gov.in), Govt of India",
                 "ranking": "Our ranking by completeness of official data, not an official ranking",
                 "fetched_at": _cache["fetched_at"]},
    }
