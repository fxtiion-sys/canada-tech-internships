"""Turn fetched jobs into listings and merge them into listings.json.

Rules:
- New posting            -> added (status "open", date_found = today)
- Posting seen again     -> fields refreshed; reopened if it was closed
- Posting gone           -> status "closed", date_closed = today
                            (only if its source was fetched successfully this run)
- source "manual"        -> never changed by the bot
- Closed for N+ days     -> moved to archive.json
"""

import re
from datetime import date, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .filters import (SENIOR_RE, categorize, classify_term, format_locations,
                      is_canadian, is_internship, is_tech)

# Lower number wins when two sources have the same posting.
PRIORITY = {"manual": 0, "greenhouse": 1, "lever": 1, "ashby": 1, "simplify": 2}

LISTING_FIELDS = ["id", "company", "role", "location", "term", "category",
                  "work_mode", "pay", "url", "source", "board", "date_posted",
                  "date_found", "status", "date_closed"]

TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_content",
                   "utm_term", "ref", "source", "src", "gh_src", "lever-source"}


class TooManyClosed(Exception):
    pass


# ---------- Selecting jobs ----------

def select(job, settings):
    """Return listing fields for a job that fits the list, or None."""
    canadian = [loc for loc in job["locations"] if is_canadian(loc)]
    if not canadian:
        return None

    role = job["role"]
    if job.get("trusted_intern"):
        if SENIOR_RE.search(role):
            return None
    elif not (is_internship(role) and is_tech(role)):
        return None

    term, fits = classify_term(job["term_texts"] + [role],
                               settings.term_start, settings.term_end)
    if fits is False:
        return None

    return {
        "id": job["id"],
        "company": job["company"],
        "role": role,
        "location": format_locations(canadian),
        "term": term,
        "category": categorize(role, job.get("category_hint", "")),
        "work_mode": job.get("work_mode", ""),
        "pay": job.get("pay", ""),
        "url": job["url"],
        "source": job["source"],
        "board": job["board"],
        "date_posted": job.get("date_posted"),
    }


# ---------- Matching the same posting from two sources ----------

def normalize_url(url):
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query) if k.lower() not in TRACKING_PARAMS]
    path = parts.path.rstrip("/")
    return urlunsplit(("https", parts.netloc.lower(), path, urlencode(query), ""))


def _simple(text):
    text = text.lower()
    text = re.sub(r"\b(inc|ltd|llc|corp|corporation|canada|technologies)\b", "", text)
    return re.sub(r"[^a-z0-9]", "", text)


def match_keys(listing):
    city = listing["location"].split("/")[0].split(",")[0]
    return [
        "url:" + normalize_url(listing["url"]),
        "job:" + "|".join([_simple(listing["company"]), _simple(listing["role"]), _simple(city)]),
    ]


def dedupe(candidates):
    """Keep one listing per posting, preferring company boards over Simplify."""
    candidates = sorted(candidates, key=lambda c: PRIORITY.get(c["source"], 9))
    kept, seen = [], set()
    for c in candidates:
        keys = match_keys(c)
        if any(k in seen for k in keys):
            continue
        seen.update(keys)
        kept.append(c)
    return kept


# ---------- Merging ----------

def merge(listings, candidates, ok_boards, today, settings):
    """Merge fresh candidates into existing listings.

    listings:   current list of listing dicts (changed in place copy is returned)
    candidates: listing fields from select(), from successful sources only
    ok_boards:  set of board keys fetched without error this run
    Returns (listings, archived, stats).
    """
    today_s = today.isoformat()
    listings = [dict(x) for x in listings]
    by_id = {x["id"]: x for x in listings}
    by_key = {}
    for x in listings:
        for k in match_keys(x):
            by_key.setdefault(k, x)

    stats = {"added": 0, "reopened": 0, "closed": 0, "archived": 0}
    seen_ids = set()

    for c in dedupe(candidates):
        match = by_id.get(c["id"])
        if match is None:
            match = next((by_key[k] for k in match_keys(c) if k in by_key), None)

        if match is not None:
            if match["source"] == "manual":
                continue
            if PRIORITY.get(c["source"], 9) > PRIORITY.get(match["source"], 9):
                # A company board already has this posting; it decides open/closed.
                continue
            if match["status"] == "closed":
                stats["reopened"] += 1
            old_id = match["id"]
            found = match.get("date_found") or today_s
            posted = match.get("date_posted") or c.get("date_posted")
            match.update(c)
            match["date_found"] = found
            match["date_posted"] = posted
            match["status"] = "open"
            match["date_closed"] = None
            if old_id != match["id"]:
                by_id.pop(old_id, None)
                by_id[match["id"]] = match
            seen_ids.add(match["id"])
        else:
            new = dict(c)
            new.update(date_found=today_s, status="open", date_closed=None)
            if not new.get("date_posted"):
                new["date_posted"] = today_s
            listings.append(new)
            by_id[new["id"]] = new
            for k in match_keys(new):
                by_key.setdefault(k, new)
            seen_ids.add(new["id"])
            stats["added"] += 1

    open_before = sum(1 for x in listings if x["status"] == "open") - stats["added"]
    to_close = [x for x in listings
                if x["status"] == "open"
                and x["source"] != "manual"
                and x["board"] in ok_boards
                and x["id"] not in seen_ids]
    limit = max(10, int(open_before * settings.max_close_ratio))
    if len(to_close) > limit:
        raise TooManyClosed(
            f"This run would close {len(to_close)} of {open_before} open postings "
            f"(limit {limit}). Nothing was saved.")
    for x in to_close:
        x["status"] = "closed"
        x["date_closed"] = today_s
    stats["closed"] = len(to_close)

    cutoff = today - timedelta(days=settings.archive_after_days)
    archived = [x for x in listings
                if x["status"] == "closed" and x.get("date_closed")
                and date.fromisoformat(x["date_closed"]) <= cutoff]
    archived_ids = {x["id"] for x in archived}
    listings = [x for x in listings if x["id"] not in archived_ids]
    stats["archived"] = len(archived)

    listings = [{f: x.get(f) for f in LISTING_FIELDS} for x in listings]
    listings.sort(key=lambda x: (x.get("date_posted") or "", x["id"]), reverse=True)
    return listings, archived, stats
