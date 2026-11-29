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
import os
import re
import urllib.request

from .db import now

SOURCE_NAME = "Employment News (employmentnews.gov.in), Govt of India"
SOURCE_URL = os.environ.get("SEVA_JOBS_URL", "https://employmentnews.gov.in/NewEmp/AllJobs.aspx?k=All")
SOURCE_SITE = "https://employmentnews.gov.in"
REFRESH_HOURS = int(os.environ.get("SEVA_JOBS_REFRESH_HOURS", "12"))
PUBLISHER_CADENCE = "weekly"  # Employment News is a weekly journal
FETCH_TIMEOUT = 12
UA = "SevaSetuIndia/1.0 (+https://sevasetu-india.onrender.com)"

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
        items.append({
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
        })
    return items


def _fetch_html(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as r:
        raw = r.read(2_000_000)
    return raw.decode("utf-8", "replace")


def _get_setting(db, key):
    row = db.one("SELECT value FROM settings WHERE key=?", (key,))
    return row["value"] if row else ""


def _set_setting(db, key, value):
    db.run("DELETE FROM settings WHERE key=?", (key,))
    db.run("INSERT INTO settings(key,value,updated_at,updated_by) VALUES(?,?,?,?)", (key, value, now(), "jobs-fetcher"))


def _stale(db):
    last = _get_setting(db, "jobs_last_ok")
    if not last:
        return True
    try:
        t = dt.datetime.fromisoformat(last)
    except ValueError:
        return True
    return (dt.datetime.now(dt.timezone.utc) - t) > dt.timedelta(hours=REFRESH_HOURS)


def refresh(db, force=False):
    """Fetch the official listing and upsert. Best-effort; errors are recorded, never hidden."""
    if not force and not _stale(db):
        return {"refreshed": False, "reason": "fresh"}
    _set_setting(db, "jobs_last_attempt", now())
    try:
        items = parse_alljobs(_fetch_html(SOURCE_URL))
    except Exception as e:
        _set_setting(db, "jobs_last_error", ("%s: %s" % (type(e).__name__, e))[:200])
        return {"refreshed": False, "error": ("fetch failed: %s" % type(e).__name__)}
    added = 0
    for j in items:
        exists = db.one("SELECT id FROM gov_jobs WHERE uid=?", (j["uid"],))
        db.run("INSERT OR IGNORE INTO gov_jobs(uid,title,org,state,kind,last_date,issued,link,source,source_url,fetched_at)"
               " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
               (j["uid"], j["title"], j["org"], j["state"], j["kind"], j["last_date"], j["issued"],
                j["link"], j["source"], j["source_url"], now()))
        if not exists:
            added += 1
    _set_setting(db, "jobs_last_ok", now())
    _set_setting(db, "jobs_last_error", "")
    return {"refreshed": True, "fetched": len(items), "added": added, "fetched_at": now()}


def jobs_payload(db, limit="30", include_expired=""):
    """Public payload. Refreshes inline only when stale; on failure serves what we have, flagged.
    Jobs whose last date has passed are hidden by default (open ones, newest first);
    include_expired=1 returns everything with open jobs still first."""
    stale_flag, err = False, ""
    if _stale(db):
        try:
            r = refresh(db)
            if r.get("error"):
                stale_flag, err = True, r["error"]
        except Exception as e:
            stale_flag, err = True, "refresh failed"
    try:
        n = max(1, min(100, int(limit)))
    except (TypeError, ValueError):
        n = 30
    today = now()[:10]
    open_where = "(last_date >= ? OR last_date IS NULL OR last_date = '')"
    cols = "uid,title,org,state,kind,last_date,issued,link,source,source_url"
    if str(include_expired) in ("1", "true", "yes"):
        rows = db.all("SELECT " + cols + " FROM gov_jobs ORDER BY CASE WHEN last_date >= ? OR last_date IS NULL OR last_date='' THEN 0 ELSE 1 END, issued DESC, id DESC LIMIT ?", (today, n))
        total = db.one("SELECT COUNT(*) c FROM gov_jobs")["c"]
    else:
        rows = db.all("SELECT " + cols + " FROM gov_jobs WHERE " + open_where + " ORDER BY issued DESC, id DESC LIMIT ?", (today, n))
        total = db.one("SELECT COUNT(*) c FROM gov_jobs WHERE " + open_where, (today,))["c"]
    hidden = db.one("SELECT COUNT(*) c FROM gov_jobs WHERE last_date <> '' AND last_date IS NOT NULL AND last_date < ?", (today,))["c"]
    return {
        "ok": True,
        "items": rows,
        "total": total,
        "meta": {
            "source": SOURCE_NAME,
            "source_url": SOURCE_URL,
            "publisher_cadence": PUBLISHER_CADENCE,
            "checked_every_hours": REFRESH_HOURS,
            "fetched_at": _get_setting(db, "jobs_last_ok"),
            "last_error": _get_setting(db, "jobs_last_error") or err,
            "stale": stale_flag,
            "expired_hidden": hidden,
        },
    }
