#!/usr/bin/env python3
"""Fetch every job source and write data/jobs.json.

Runs in GitHub Actions (outside Render - the sources block Render's
datacenter IPs). Facts only: title, org, dates and the official link; the
app links out, it never copies forms. A source that fails is recorded in
"errors" and never overwrites good data: with zero items the existing file
stays untouched.
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app import sevjobs  # noqa: E402


def collect(fetch_html=sevjobs._fetch_html):
    items, errors = [], []
    for src in sevjobs.SOURCES:
        try:
            items.extend(src["parse"](fetch_html(src["url"])))
        except Exception as e:
            errors.append("%s: %s" % (src["key"], type(e).__name__))
    # Second pass: copy documents/eligibility verbatim from each item's own detail
    # page where the page carries them (capped; failures skip the item silently).
    try:
        sevjobs.enrich_documents(items, fetch_html,
                                 max_items=int(os.environ.get("JOBS_DETAILS_MAX", "60")))
    except Exception as e:
        errors.append("details: %s" % type(e).__name__)
    return items, errors


def write_jobs(items, errors, out_path=None):
    out_path = out_path or os.path.join(ROOT, "data", "jobs.json")
    if not items:
        print("no items fetched; keeping existing file. errors:", errors)
        return 1 if not os.path.exists(out_path) else 0
    payload = {
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "pipeline": "github-actions",
        "items": items,
        "errors": errors,
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print("wrote %d items to %s; errors: %s" % (len(items), out_path, errors or "none"))
    return 0


def main():
    items, errors = collect()
    return write_jobs(items, errors)


if __name__ == "__main__":
    sys.exit(main())
