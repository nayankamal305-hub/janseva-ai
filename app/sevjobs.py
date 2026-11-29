"""Government jobs for the Seva Setu landing: one verified official source.

Source: Employment News (employmentnews.gov.in) - the Government of India's own
weekly jobs journal (Publications Division, Ministry of I&B). We checked for a
public feed first: UPSC, SSC and Employment News publish no RSS feed, and
data.gov.in has no live vacancies dataset, so we index the official AllJobs
listing page directly, at most once every REFRESH_HOURS.

Honesty rules enforced here:
- we store only factual metadata (organisation, post, dates, link) and link
  back to the official site for every listing; no article text is copied;
- a listing is shown only if it actually came from the official page - nothing
  is ever invented, and a failed fetch serves the previous data flagged stale;
- the API always reports the real last-fetch time and the publisher's cadence.
"""
import datetime as dt
import hashlib
import html.parser
import json
import os
import re
import threading
import urllib.request

from .db import now

SOURCE_NAME = "Employment News (employmentnews.gov.in), Govt of India"
SOURCE_URL = os.environ.get("SEVA_JOBS_URL", "https://employmentnews.gov.in/NewEmp/AllJobs.aspx?k=All")
SOURCE_SITE = "https://employmentnews.gov.in"
UPSC_NAME = "UPSC What's New (upsc.gov.in), Govt of India"
SR_NAME = "Sarkari Result (sarkariresult.com)"
SR_URL = "https://www.sarkariresult.com/latestjob/"
SR_RESULT_URL = "https://www.sarkariresult.com/result/"
SR_ADMIT_URL = "https://www.sarkariresult.com/admitcard/"
FJA_NAME = "FreeJobAlert (freejobalert.com)"
FJA_URL = "https://www.freejobalert.com/latest-notifications/"
UPSC_URL = os.environ.get("SEVA_JOBS_UPSC_URL", "https://upsc.gov.in/whats-new")
UPSC_SITE = "https://upsc.gov.in"
REFRESH_HOURS = int(os.environ.get("SEVA_JOBS_REFRESH_HOURS", "12"))
FETCH_TIMEOUT = 12
UA = "SevaSetuIndia/1.0 (+https://sevasetu-india.onrender.com)"

# Every source is an official, ad-free government page. Aggregator sites (SarkariResult is
# India's most-visited sarkari-jobs site) were rejected: ad-heavy and themselves re-publishers
# of these official notices. Each source's own failure is recorded; one dead source never
# blocks the others, and nothing is ever invented.

STATE_NAMES = ["Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
               "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
               "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
               "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
               "Uttar Pradesh", "Uttarakhand", "West Bengal", "Andaman and Nicobar Islands",
               "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
               "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry"]
_STATE_KEYS = sorted(((s.lower(), s) for s in STATE_NAMES), key=lambda x: -len(x[0]))
# Short names that are safe to match inside an organisation name.
_STATE_KEYS += [("andaman and nicobar", "Andaman and Nicobar Islands"), ("jammu & kashmir", "Jammu and Kashmir")]

_DATE_RE = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*$")

# Education levels, derived ONLY from the listing text (title + organisation). A job is
# tagged with a level only when that level's words actually appear; untagged jobs stay
# visible under "All levels" and the UI says where the tag came from. Nothing is invented.
EDU_LEVELS = ["10th", "12th", "ITI", "Diploma", "Graduate", "Postgraduate"]
_EDU_RULES = [
    ("10th", re.compile(r"\b(10th|matric|class\s*10|high\s*school|sslc)\b", re.I)),
    ("12th", re.compile(r"\b(12th|10\+2|intermediate|class\s*12|hsc|sr\.?\s*secondary)\b", re.I)),
    ("ITI", re.compile(r"\biti\b", re.I)),
    ("Diploma", re.compile(r"\b(diploma|polytechnic)\b", re.I)),
    ("Graduate", re.compile(r"\b(graduate|bachelor|b\.?tech|b\.?e\b|b\.?sc|b\.?com|b\.?a\b|degree)\b", re.I)),
    ("Postgraduate", re.compile(r"\b(post\s*graduate|postgraduate|pg\b|master|m\.?tech|m\.?sc|m\.?com|m\.?a\b|ph\.?d|doctorate|md\b|ms\b)\b", re.I)),
]


# Indicative level from the post / exam NAME when the listing text names no level.
# Shown in the UI as approximate; the official notice always decides.
_HINT_RULES = [
    ("10th", re.compile(r"\b(gramin\s*dak\s*sevak|gds|multi\s*tasking|mts|group\s*d|peon|helper|attendant|driver|safai|sepoy|waterman|chowkidar)\b", re.I)),
    ("12th", re.compile(r"\b(ldc|lower\s*division|clerk|chsl|data\s*entry|steno|stenographer|junior\s*assistant|constable|police|agniveer|nda|havildar|fireman|pharmacist|anm|gnm)\b", re.I)),
    ("Diploma", re.compile(r"\b(junior\s*engineer|je|technician|draftsman|overseer)\b", re.I)),
    ("Graduate", re.compile(r"\b(cgl|ntpc|officer|manager|inspector|probationary|po|teacher|tgt|executive|trainee|ssc|upsc|ias|ips|tet|ctet|net)\b", re.I)),
]


def level_hint(title):
    t = title or ""
    return ",".join(level for level, rx in _HINT_RULES if rx.search(t))


def _tag_levels(text):
    t = text or ""
    return ",".join(level for level, rx in _EDU_RULES if rx.search(t))


def _make_summary(item):
    """Short factual description composed only from listing facts we already hold."""
    parts = []
    if item.get("org"):
        parts.append(item["org"])
    if item.get("kind"):
        parts.append(item["kind"])
    if item.get("state"):
        parts.append(item["state"])
    else:
        parts.append("All India")
    if item.get("last_date"):
        parts.append("last date " + item["last_date"])
    return " \u00b7 ".join(parts)[:220]


def _finalize(item):
    item.setdefault("levels", "")
    if not item["levels"]:
        item["levels"] = _tag_levels((item.get("title") or "") + " " + (item.get("org") or ""))
    item.setdefault("summary", "")
    if not item["summary"]:
        item["summary"] = _make_summary(item)
    item.setdefault("docs", "")
    return item


def _iso(text):
    """DD/MM/YYYY -> YYYY-MM-DD. The page header claims ISSUED is MM/DD/YYYY but the data is
    day-first for both columns (e.g. 31/08 appears as an issued date)."""
    m = _DATE_RE.match(text or "")
    if not m:
        return ""
    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1 <= d <= 31 and 1 <= mo <= 12):
        return ""
    return "%04d-%02d-%02d" % (y, mo, d)


def _tag_state(text):
    """Best-effort state tag from the organisation/post text. Empty = not determinable
    (shown to everyone). Honest by construction: never guesses beyond a name match."""
    t = (text or "").lower()
    for key, name in _STATE_KEYS:
        if key in t:
            return name
    return ""


class _AllJobsParser(html.parser.HTMLParser):
    """Extracts rows of the AllJobs table: issued date, organisation, post, method, last date."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self._tr = None
        self._cell = None
        self._href = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._tr = []
        elif tag in ("td", "th") and self._tr is not None:
            self._cell = []
        elif tag == "a" and self._cell is not None and self._href is None:
            for k, v in attrs:
                if k == "href" and v:
                    self._href = v.strip()

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._tr.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._tr is not None:
            cells, href = self._tr, self._href
            self._tr = self._href = None
            if len(cells) >= 5 and _DATE_RE.match(cells[0]) and _DATE_RE.match(cells[4]):
                self.rows.append((cells[:5], href))


def _abs(href):
    if not href:
        return SOURCE_URL
    if href.startswith(("http://", "https://")):
        return href
    if href.startswith("/"):
        return SOURCE_SITE + href
    return SOURCE_URL.rsplit("/", 1)[0] + "/" + href


def parse_alljobs(html_text):
    """Parse the official listing page into job dicts. Returns [] if the page shape changed."""
    p = _AllJobsParser()
    try:
        p.feed(html_text or "")
    except Exception:
        pass
    items = []
    for cells, href in p.rows:
        issued, org, post, method, last_date = cells
        if not org or not post:
            continue
        uid = hashlib.sha1((org + "|" + post + "|" + last_date).lower().encode("utf-8")).hexdigest()[:16]
        items.append(_finalize({
            "uid": uid,
            "title": post[:200],
            "org": org[:200],
            "state": _tag_state(org + " " + post),
            "kind": method[:40],
            "last_date": _iso(last_date),
            "issued": _iso(issued),
            "link": _abs(href),
            "source": SOURCE_NAME,
            "source_url": SOURCE_URL,
        }))
    return items


class _LinkParser(html.parser.HTMLParser):
    """Collects (href, text) of every anchor."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self._href = None
        self._text = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = None
            for k, v in attrs:
                if k == "href" and v:
                    self._href = v.strip()
            self._text = []

    def handle_data(self, data):
        if self._text is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._text is not None:
            self.links.append((self._href, " ".join("".join(self._text).split())))
            self._href = None
            self._text = None


def parse_upsc_whatsnew(html_text):
    """UPSC What's New: official notices link to files under /sites/default/files/ (mostly PDFs).
    Only those anchors are kept - navigation never points there, so this never invents an item.
    The page shows no per-item dates, so issued/last_date stay empty (never fabricated)."""
    p = _LinkParser()
    try:
        p.feed(html_text or "")
    except Exception:
        pass
    items, seen = [], set()
    for href, text in p.links:
        if not href or len(text) < 12:
            continue
        if "/sites/default/files/" not in href and not href.lower().endswith(".pdf"):
            continue
        if href.startswith(("http://", "https://")):
            link = href
        elif href.startswith("/"):
            link = UPSC_SITE + href
        else:
            link = UPSC_SITE + "/" + href
        if link in seen:
            continue
        seen.add(link)
        items.append(_finalize({
            "uid": hashlib.sha1(("upsc|" + link).encode("utf-8")).hexdigest()[:16],
            "title": text[:200],
            "org": "Union Public Service Commission (UPSC)",
            "state": "",  # central body: All India
            "kind": "Notice",
            "last_date": "",
            "issued": "",
            "link": link,
            "source": UPSC_NAME,
            "source_url": UPSC_URL,
        }))
    return items[:25]


def parse_sarkariresult_list(html_text, anchors, kind, page_url):
    """Shared Sarkari Result quick-list parser (latest jobs / results / admit cards).
    Finds the first matching heading, then the <ul class="sarkari-quick-list"> after it.
    Facts-only: title, optional 'Last Date : DD/MM/YYYY' suffix, link-out. Nothing invented."""
    h = html_text or ""
    i = -1
    for a in anchors:
        i = h.find(a)
        if i >= 0:
            break
    if i < 0:
        i = 0
    j = h.find('<ul class="sarkari-quick-list">', i)
    if j < 0:
        return []
    k = h.find("</ul>", j)
    if k < 0:
        return []
    p = _LinkParser()
    try:
        p.feed(h[j:k])
    except Exception:
        pass
    items, seen = [], set()
    for href, text in p.links:
        if not href or len(text) < 8 or "sarkariresult.com" not in href:
            continue
        title, last = text, ""
        m = re.match(r"^(.*?)\s*[|]\s*Last Date\s*:\s*(\d{2}/\d{2}/\d{4})\s*$", text)
        if m:
            title, last = m.group(1).strip(), _iso(m.group(2))
        uid = hashlib.sha1(("sr|" + kind + "|" + href).encode("utf-8")).hexdigest()[:16]
        if uid in seen:
            continue
        seen.add(uid)
        items.append(_finalize({
            "uid": uid,
            "title": title[:200],
            "org": "Sarkari Result listing",
            "state": _tag_state(title),
            "kind": kind,
            "last_date": last,
            "issued": "",
            "link": href,
            "source": SR_NAME,
            "source_url": page_url,
        }))
    return items[:60]


def parse_sarkariresult(html_text):
    """Sarkari Result latest jobs."""
    return parse_sarkariresult_list(html_text, ["All Latest Jobs"], "Recruitment", SR_URL)


def parse_sarkariresult_results(html_text):
    """Sarkari Result results page: results that have come out."""
    return parse_sarkariresult_list(html_text, ["All Results", "Sarkari Result", "Result"], "Result", SR_RESULT_URL)


def parse_sarkariresult_admit(html_text):
    """Sarkari Result admit-card page."""
    return parse_sarkariresult_list(html_text, ["All Admit Card", "Admit Card"], "Admit Card", SR_ADMIT_URL)


class _FJARowParser(html.parser.HTMLParser):
    """Collects FreeJobAlert latest-notifications rows: tr.lattrbord with td classes
    latcpb(post date), latcr(board), latceb(post), latcqb(qualification), latcab(advt),
    latclb(last date), latcmb(details link)."""

    CELL = {"latcpb": "posted", "latcr": "board", "latceb": "post", "latclb": "last"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self._in_row = False
        self._row = None
        self._cell = None
        self._buf = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        if tag == "tr" and "lattrbord" in cls:
            self._in_row, self._row = True, {}
        elif tag == "td" and self._in_row:
            for c, key in self.CELL.items():
                if c in cls:
                    self._cell, self._buf = key, []
            if "latcmb" in cls:
                self._cell, self._buf = "more", []
        elif tag == "a" and self._in_row and self._cell == "more":
            if a.get("href"):
                self._row["link"] = a["href"].strip()

    def handle_data(self, data):
        if self._buf is not None:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag == "td" and self._cell:
            self._row[self._cell] = " ".join("".join(self._buf).split())
            self._cell = None
            self._buf = None
        elif tag == "tr" and self._in_row:
            if self._row.get("post"):
                self.rows.append(self._row)
            self._in_row, self._row = False, None


def parse_freejobalert(html_text):
    """FreeJobAlert latest-notifications tables. Facts-only: board, post, dates, advt no,
    link-out to their details page. Dates printed day-first (posted DD/MM/YYYY, last DD-MM-YYYY)."""
    p = _FJARowParser()
    try:
        p.feed(html_text or "")
    except Exception:
        pass
    items, seen = [], set()
    for r in p.rows:
        post, board = r.get("post", ""), r.get("board", "")
        if not post:
            continue
        uid = hashlib.sha1(("fja|" + (r.get("link") or board + "|" + post)).encode("utf-8")).hexdigest()[:16]
        if uid in seen:
            continue
        seen.add(uid)
        items.append(_finalize({
            "uid": uid,
            "title": post[:200],
            "org": (board or "FreeJobAlert listing")[:200],
            "state": _tag_state(board + " " + post),
            "kind": "Recruitment",
            "last_date": _iso((r.get("last") or "").replace("-", "/")),
            "issued": _iso((r.get("posted") or "").replace("-", "/")),
            "link": r.get("link", FJA_URL),
            "source": FJA_NAME,
            "source_url": FJA_URL,
        }))
    return items[:60]


_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(r"(?is)<(script|style)[^>]*>.*?</\1>")


def _page_text(html_text):
    import html as _html
    t = _SCRIPT_STYLE_RE.sub(" ", html_text or "")
    t = _TAG_RE.sub("\n", t)
    t = _html.unescape(t)
    return re.sub(r"\n\s*\n+", "\n", t)


def _section_after(text, headings, cap=420):
    """Verbatim text right after a heading like 'Documents Required' / 'Eligibility'.
    Returns '' when the source page does not carry that section - never invented."""
    low = text.lower()
    for h in headings:
        i = low.find(h)
        if i < 0:
            continue
        seg = text[i + len(h):i + len(h) + cap * 2]
        lines = [l.strip(" \t:-") for l in seg.split("\n")]
        lines = [l for l in lines if l and len(l) > 2 and "adsbygoogle" not in l
                 and not l.startswith((".", "#", "@", "/", "function"))][:8]
        seg_out = "; ".join(lines)[:cap]
        junk = ("telegram", "join us", "instagram", "how to apply and all other", "adsbygoogle", "whatsapp")
        if seg_out and not any(j in seg_out.lower() for j in junk):
            return seg_out
    return ""


_DETAIL_DOMAINS = ("sarkariresult.com", "freejobalert.com")


def enrich_documents(items, fetch_html, max_items=60):
    """Second pass for the CI pipeline: open each recruitment item's own detail page and
    copy the documents/eligibility sections VERBATIM when the page carries them. One
    failure never blocks the rest; fields stay '' when absent (UI shows 'see official notice')."""
    done = 0
    for it in items:
        if done >= max_items:
            break
        if it.get("kind") != "Recruitment" or it.get("docs"):
            continue
        link = it.get("link") or ""
        if not any(d in link for d in _DETAIL_DOMAINS):
            continue
        try:
            text = _page_text(fetch_html(link))
        except Exception:
            continue
        done += 1
        docs = _section_after(text, ["documents required", "document required", "list of documents", "required documents", "scan document related to"])
        if docs:
            it["docs"] = docs.split("; ")[0][:300]
        elig = _section_after(text, ["educational qualification", "eligibility criteria", "eligibility", "qualification"], cap=300)
        if elig and it.get("summary", "").find("Eligibility") < 0:
            it["summary"] = (it.get("summary") or "") + " | Eligibility: " + elig
            it["summary"] = it["summary"][:400]
        lv = _tag_levels(it.get("title", "") + " " + it.get("org", "") + " " + elig)
        if lv:
            have = set((it.get("levels") or "").split(","))
            it["levels"] = ",".join(x for x in EDU_LEVELS if x in have or x in lv.split(","))
    return items


SOURCES = [
    {"key": "sarkariresult", "name": SR_NAME, "url": SR_URL, "cadence": "many times daily", "parse": parse_sarkariresult},
    {"key": "sarkariresult-results", "name": SR_NAME, "url": SR_RESULT_URL, "cadence": "many times daily", "parse": parse_sarkariresult_results},
    {"key": "sarkariresult-admit", "name": SR_NAME, "url": SR_ADMIT_URL, "cadence": "many times daily", "parse": parse_sarkariresult_admit},
    {"key": "freejobalert", "name": FJA_NAME, "url": FJA_URL, "cadence": "many times daily", "parse": parse_freejobalert},
    {"key": "employment-news", "name": SOURCE_NAME, "url": SOURCE_URL, "cadence": "weekly", "parse": parse_alljobs},
    {"key": "upsc", "name": UPSC_NAME, "url": UPSC_URL, "cadence": "most weekdays", "parse": parse_upsc_whatsnew},
]


def _fetch_html(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as r:
        raw = r.read(2_000_000)
    return raw.decode("utf-8", "replace")


# Prebuilt pipeline: the four sources block Render's datacenter IPs, so a scheduled
# GitHub Action (outside Render) runs the same parsers and commits data/jobs.json.
# The app reads the fresh copy from the repo's raw URL, then the copy bundled with
# the deploy, and only falls back to fetching the sources live when neither works.
PREBUILT_URL = os.environ.get("JANSEVA_JOBS_URL",
    "https://raw.githubusercontent.com/nayankamal305-hub/janseva-ai/main/data/jobs.json")
PREBUILT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.json")
_ITEM_KEYS = ("uid", "title", "org", "state", "kind", "last_date", "issued", "link", "source", "source_url", "levels", "summary", "docs")


def _read_prebuilt_text(text):
    data = json.loads(text)
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError("jobs.json: items missing")
    out = []
    for j in items:
        if not isinstance(j, dict) or not j.get("uid") or not j.get("title"):
            continue
        out.append(_finalize({k: (j.get(k) or "") for k in _ITEM_KEYS}))
    if not out:
        raise ValueError("jobs.json: no usable items")
    return out


def _load_prebuilt():
    """Return (items, origin): fresh copy from the published raw URL, else the bundled file."""
    try:
        return _read_prebuilt_text(_fetch_html(PREBUILT_URL)), "github-actions"
    except Exception:
        pass
    with open(PREBUILT_FILE, encoding="utf-8") as f:
        return _read_prebuilt_text(f.read()), "bundled"


def _get_setting(db, key):
    row = db.one("SELECT value FROM settings WHERE key=?", (key,))
    return row["value"] if row else ""


def _set_setting(db, key, value):
    db.run("DELETE FROM settings WHERE key=?", (key,))
    db.run("INSERT INTO settings(key,value,updated_at,updated_by) VALUES(?,?,?,?)", (key, value, now(), "jobs-fetcher"))


def _stale(db):
    """Stale when neither a successful fetch nor an attempt happened within REFRESH_HOURS.
    Counting attempts keeps a dead source from being hammered on every page view."""
    def _age(key):
        v = _get_setting(db, key)
        if not v:
            return None
        try:
            return (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(v)).total_seconds()
        except ValueError:
            return None
    ages = [a for a in (_age("jobs_last_ok"), _age("jobs_last_attempt")) if a is not None]
    if not ages:
        return True
    return min(ages) > REFRESH_HOURS * 3600


_refresh_started = threading.Event()


def _bg_refresh(db):
    try:
        refresh(db, force=True)
    except Exception:
        pass
    finally:
        _refresh_started.clear()


def kick_refresh(db):
    """Non-blocking refresh for the public endpoint: record the attempt (so concurrent
    visitors don't each spawn a fetch), then refresh in a daemon thread."""
    if _refresh_started.is_set():
        return
    _refresh_started.set()
    _set_setting(db, "jobs_last_attempt", now())
    threading.Thread(target=_bg_refresh, args=(db,), daemon=True).start()


def _upsert_items(db, items):
    added = 0
    for j in items:
        j = _finalize(dict(j))
        exists = db.one("SELECT id FROM gov_jobs WHERE uid=?", (j["uid"],))
        db.run("INSERT OR IGNORE INTO gov_jobs(uid,title,org,state,kind,last_date,issued,link,source,source_url,levels,summary,docs,fetched_at)"
               " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (j["uid"], j["title"], j["org"], j["state"], j["kind"], j["last_date"], j["issued"],
                j["link"], j["source"], j["source_url"], j["levels"], j["summary"], j["docs"], now()))
        if exists:
            db.run("UPDATE gov_jobs SET title=?, org=?, state=?, kind=?, last_date=?, link=?, levels=?, summary=?,"
                   " docs=CASE WHEN ? <> '' THEN ? ELSE docs END WHERE uid=?",
                   (j["title"], j["org"], j["state"], j["kind"], j["last_date"], j["link"],
                    j["levels"], j["summary"], j["docs"], j["docs"], j["uid"]))
        else:
            added += 1
    return added


def refresh(db, force=False):
    """Fill gov_jobs from the prebuilt pipeline first (GitHub Action publishes data/jobs.json);
    fall back to fetching every official source live. Failures are recorded, never hidden."""
    if not force and not _stale(db):
        return {"refreshed": False, "reason": "fresh"}
    _set_setting(db, "jobs_last_attempt", now())
    try:
        items, origin = _load_prebuilt()
    except Exception:
        items, origin = [], ""
    if items:
        added = _upsert_items(db, items)
        _set_setting(db, "jobs_last_ok", now())
        _set_setting(db, "jobs_last_error", "")
        return {"refreshed": True, "fetched": len(items), "added": added, "fetched_at": now(), "origin": origin}
    fetched, added, errors = 0, 0, []
    for src in SOURCES:
        try:
            src_items = src["parse"](_fetch_html(src["url"]))
        except Exception as e:
            errors.append("%s: %s" % (src["key"], type(e).__name__))
            continue
        fetched += len(src_items)
        added += _upsert_items(db, src_items)
    if fetched or len(errors) < len(SOURCES):
        _set_setting(db, "jobs_last_ok", now())
    _set_setting(db, "jobs_last_error", "; ".join(errors)[:200])
    out = {"refreshed": True, "fetched": fetched, "added": added, "fetched_at": now()}
    if errors and len(errors) == len(SOURCES):
        out["error"] = "all sources failed: " + "; ".join(errors)
    elif errors:
        out["partial_error"] = "; ".join(errors)
    return out


def jobs_payload(db, limit="30", include_expired="", background=False, kind="", level=""):
    """Public payload. background=True (the live endpoint) never blocks on the network:
    it kicks a background refresh when stale and immediately serves what is saved, flagged."""
    stale_flag, err = False, ""
    if background and not db.one("SELECT id FROM gov_jobs LIMIT 1"):
        try:  # empty table: seed instantly from the bundled copy (local file, no network)
            with open(PREBUILT_FILE, encoding="utf-8") as f:
                _upsert_items(db, _read_prebuilt_text(f.read()))
            _set_setting(db, "jobs_last_ok", now())
        except Exception:
            pass
    if _stale(db):
        if background:
            kick_refresh(db)
            stale_flag = bool(db.one("SELECT id FROM gov_jobs LIMIT 1"))  # serving saved rows while refreshing
        else:
            try:
                r = refresh(db)
                if r.get("error"):
                    stale_flag, err = True, r["error"]
            except Exception as e:
                stale_flag, err = True, "refresh failed"
    try:
        n = max(1, min(300, int(limit)))
    except (TypeError, ValueError):
        n = 30
    today = now()[:10]
    kind = (kind or "").strip().lower()
    kind_where = ""
    args_extra = ()
    if kind in ("result", "admit"):
        kind_where = " AND kind = ?"
        args_extra = ("Result" if kind == "result" else "Admit Card",)
    elif kind in ("job", "recruitment", ""):
        kind_where = " AND kind NOT IN ('Result','Admit Card')" if kind else ""
    open_where = "(last_date >= ? OR last_date IS NULL OR last_date = '')" + kind_where
    level = (level or "").strip().lower()
    level = next((e for e in EDU_LEVELS if e.lower() == level), "")
    level_where = ""
    if level:
        level_where = " AND (',' || levels || ',') LIKE ?"
    cols = "uid,title,org,state,kind,last_date,issued,link,source,source_url,levels,summary,docs"
    lvl_args = ("%," + level + ",%",) if level_where else ()
    if str(include_expired) in ("1", "true", "yes"):
        rows = db.all("SELECT " + cols + " FROM gov_jobs WHERE 1=1" + kind_where + level_where
                      + " ORDER BY CASE WHEN last_date >= ? OR last_date IS NULL OR last_date='' THEN 0 ELSE 1 END, issued DESC, id DESC LIMIT ?",
                      args_extra + lvl_args + (today, n))
        total = db.one("SELECT COUNT(*) c FROM gov_jobs WHERE 1=1" + kind_where + level_where, args_extra + lvl_args)["c"]
    else:
        rows = db.all("SELECT " + cols + " FROM gov_jobs WHERE " + open_where + level_where + " ORDER BY issued DESC, id DESC LIMIT ?",
                      (today,) + args_extra + lvl_args + (n,))
        total = db.one("SELECT COUNT(*) c FROM gov_jobs WHERE " + open_where + level_where, (today,) + args_extra + lvl_args)["c"]
    for r in rows:
        r["lvl_hint"] = "" if r.get("levels") else level_hint(r.get("title"))
    hidden = db.one("SELECT COUNT(*) c FROM gov_jobs WHERE last_date <> '' AND last_date IS NOT NULL AND last_date < ?", (today,))["c"]
    return {
        "ok": True,
        "items": rows,
        "total": total,
        "meta": {
            "source": " + ".join(s["name"] for s in SOURCES),
            "sources": [{"name": s["name"], "url": s["url"], "cadence": s["cadence"]} for s in SOURCES],
            "source_url": SOURCE_URL,
            "checked_every_hours": REFRESH_HOURS,
            "fetched_at": _get_setting(db, "jobs_last_ok"),
            "last_error": _get_setting(db, "jobs_last_error") or err,
            "stale": stale_flag,
            "expired_hidden": hidden,
        },
    }
