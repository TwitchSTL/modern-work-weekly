#!/usr/bin/env python3
"""
learn_updates.py - Documentation Updates from Microsoft Learn, for products
with no working public
GitHub doc repo (Intune, Defender, Purview, Teams, SharePoint, Exchange, Viva,
Copilot admin).

Two feeds are merged because neither is enough alone: the sitemaps list every
page but can lag by a week or more, and the search RSS is fresher but returns
only 100 items per query, not in date order.

A Learn date means "page updated". It does not say what changed.

Usage:  python learn_updates.py [--days 7]
"""

import argparse
import html
import json
import logging
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import requests

log = logging.getLogger(__name__)

BASE = "https://learn.microsoft.com"
MAX_PER_PILLAR = 10
BULK_PAGES_PER_DAY = 25  # more than this from one sitemap on one day = bulk republish
BULK_PAGES_SAME_MINUTE = 8  # same test for search results, which are only a sample

# What's-new and release-note pages survive the bulk filter: a monthly product
# release can legitimately touch many pages at once.
ALWAYS_KEEP = ("whats-new", "release-note")

LEARN_SOURCES = {
    "Endpoint & Device Management": {
        "max": 15,
        "sitemaps": ["intune", "autopilot", "windows-365"],
        "searches": ["intune", "intune what's new", "windows autopilot", "windows 365"],
        "include": ["/en-us/intune/", "/en-us/autopilot/", "/en-us/windows-365/"],
        "exclude": ["/developer/"],
    },
    "Security & Compliance": {
        "max": 15,
        "sitemaps": ["defender-endpoint", "defender-office-365", "defender-xdr",
                     "defender-for-identity", "defender-cloud-apps",
                     "defender-vulnerability-management", "defender-business", "purview"],
        "searches": ["defender for endpoint", "defender for office 365", "defender xdr",
                     "defender for identity", "defender for cloud apps",
                     "purview data loss prevention", "purview sensitivity labels",
                     "purview what's new"],
        "include": ["/en-us/defender", "/en-us/purview/"],
        "exclude": ["/developer/"],
    },
    "Collaboration & Productivity": {
        "sitemaps": ["microsoftteams", "sharepoint", "exchange"],
        "searches": ["teams", "sharepoint", "onedrive", "exchange online"],
        "include": ["/microsoftteams/", "/sharepoint/", "/exchange/", "/onedrive/"],
        "exclude": ["/platform/", "/sharepoint/dev/", "/exchange/client-developer/"],
    },
    "Employee Experience": {
        "sitemaps": ["viva"],
        "searches": ["viva engage", "viva insights", "viva learning"],
        "include": ["/viva/"],
        "exclude": [],
    },
    "AI & Copilot": {
        "sitemaps": ["copilot", "microsoft-365"],
        "searches": ["microsoft 365 copilot", "copilot admin"],
        "include": ["/en-us/copilot/", "/microsoft-365/copilot/"],
        "exclude": ["/extensibility/", "/developer/"],
    },
}


def _get(url, params=None):
    resp = requests.get(url, params=params, timeout=30,
                        headers={"User-Agent": "ModernWorkWeekly/1.0"})
    resp.raise_for_status()
    return resp.text


def _date(text):
    try:
        d = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        try:
            d = parsedate_to_datetime(text)
        except (TypeError, ValueError):
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _in_scope(url, cfg):
    path = url.replace(BASE, "")
    if path.endswith("/"):  # product landing pages
        return False
    return any(p in path for p in cfg["include"]) and not any(p in path for p in cfg["exclude"])


def _title_from_url(url):
    return url.rstrip("/").split("/")[-1].replace("-", " ").capitalize()


def _clean_summary(text):
    # Drop a leading llms.txt pointer and Learn's on-page menu text.
    text = re.sub(r"^Documentation index: \S+\s*", "", text.strip())
    text = re.sub(r"\s*(Summarize this article for me|In this article)\b:?", "", text)
    return text.strip()[:300]


def _clean_title(text):
    # "What's new - Microsoft Defender for Cloud Apps": keep the product when the
    # page name alone would not say which product it is.
    name, sep, product = text.rpartition(" - ")
    if not sep:
        return text
    return f"{name} ({product})" if len(name.split()) <= 2 else name


def fetch_pillar(pillar, cfg, since, until, get=_get):
    found = {}
    bulk_days = set()  # (product folder, date)

    for name in cfg["sitemaps"]:
        try:
            xml = get(f"{BASE}/_sitemaps/{name}_en-us_1.xml")
        except requests.RequestException as e:
            log.warning(f"  Learn sitemap {name} failed: {e}")
            continue
        per_day = {}
        for url, lastmod in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", xml):
            d = _date(lastmod)
            if d and since <= d <= until and _in_scope(url, cfg):
                per_day.setdefault(d.date(), []).append((html.unescape(url), d))
        for day, pages in per_day.items():
            keep = [(u, d) for u, d in pages if any(k in u for k in ALWAYS_KEEP)]
            if len(pages) > BULK_PAGES_PER_DAY:
                log.info(f"  Learn {name}: skipping {len(pages)} pages all dated {day} (bulk republish)")
                bulk_days.update((u.split("/")[4], day) for u, _ in pages)
                pages = keep
            for url, d in pages:
                found[url] = {"date": d, "title": _title_from_url(url), "summary": ""}

    for query in cfg["searches"]:
        try:
            root = ET.fromstring(get(f"{BASE}/api/search/rss", {"search": query, "locale": "en-us"}))
        except (requests.RequestException, ET.ParseError) as e:
            log.warning(f"  Learn search '{query}' failed: {e}")
            continue
        for item in root.iter("item"):
            url = (item.findtext("link") or "").strip()
            d = _date(item.findtext("pubDate") or "")
            if not (url and d and since <= d <= until and _in_scope(url, cfg)):
                continue
            found[url] = {
                "date": d,
                "title": _clean_title(item.findtext("title") or _title_from_url(url)),
                "summary": _clean_summary(item.findtext("description") or ""),
            }

    # A stale sitemap cannot reveal a bulk republish, so check timestamps too.
    stamps = {}
    for u, v in found.items():
        stamps.setdefault((u.split("/")[4], v["date"].replace(second=0, microsecond=0)), []).append(u)
    for urls in stamps.values():
        if len(urls) > BULK_PAGES_SAME_MINUTE:
            log.info(f"  Learn {pillar}: skipping {len(urls)} {urls[0].split('/')[4]} pages with one timestamp")
            for u in urls:
                if not any(k in u for k in ALWAYS_KEEP):
                    found.pop(u)

    rows = [(u, v) for u, v in found.items()
            if (u.split("/")[4], v["date"].date()) not in bulk_days
            or any(k in u for k in ALWAYS_KEEP)]
    # What's-new pages first, then pages with a summary the digest can use, then newest.
    rows.sort(key=lambda r: (any(k in r[0] for k in ALWAYS_KEEP), bool(r[1]["summary"]), r[1]["date"]),
              reverse=True)
    # Take turns between products so one busy product cannot fill the whole list.
    queues = {}
    for row in rows:
        queues.setdefault(row[0].split("/")[4], []).append(row)
    ordered = []
    while any(queues.values()):
        ordered.extend(q.pop(0) for q in queues.values() if q)
    cap = cfg.get("max", MAX_PER_PILLAR)
    log.info(f"  Learn {pillar}: {len(rows)} updated page(s), keeping {min(len(rows), cap)}")
    return [{
        "id": f"learn-{v['date'].date()}-{u}",
        "source": "Microsoft Learn",
        "title": v["title"],
        "body": f"Learn page updated. Page summary: {v['summary']}",
        "url": u,
        "date": v["date"].isoformat(),
        "repo": "Microsoft Learn",
        "page_updated_only": True,
        "summary": v["summary"],
    } for u, v in ordered[:cap]]


def fetch_all_learn_updates(days=7, since=None, until=None, get=_get):
    until = until or datetime.now(timezone.utc)
    since = since or until - timedelta(days=days)
    results = {}
    for pillar, cfg in LEARN_SOURCES.items():
        items = fetch_pillar(pillar, cfg, since, until, get)
        if items:
            results[pillar] = items
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7)
    json.dump(fetch_all_learn_updates(days=parser.parse_args().days), sys.stdout, indent=2)
    print()
