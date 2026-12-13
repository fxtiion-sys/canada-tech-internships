"""Lever public postings API.

Docs: https://github.com/lever/postings-api
GET https://api.lever.co/v0/postings/{slug}?mode=json
"""

from urllib.parse import quote

from .. import http
from ..config import to_date
from ..filters import guess_work_mode

API = "https://api.lever.co/v0/postings/{slug}?mode=json"

WORKPLACE = {"remote": "Remote", "hybrid": "Hybrid", "onsite": "On-site", "on-site": "On-site"}


def _pay(salary):
    if not salary or salary.get("min") is None:
        return ""
    currency = salary.get("currency", "")
    prefix = "CA$" if currency == "CAD" else ("$" if currency == "USD" else f"{currency} ")
    interval = {"per-hour-wage": "/hr", "per-year-salary": "/yr"}.get(salary.get("interval"), "")
    low, high = salary["min"], salary.get("max")
    if high and high != low:
        return f"{prefix}{low:,}–{high:,}{interval}"
    return f"{prefix}{low:,}{interval}"


def fetch(board):
    data = http.get_json(API.format(slug=quote(board.slug, safe="")))
    jobs = []
    for item in data:
        categories = item.get("categories") or {}
        locations = categories.get("allLocations") or [categories.get("location", "")]
        title = item.get("text", "").strip()
        jobs.append({
            "id": f"{board.key}:{item['id']}",
            "source": "lever",
            "board": board.key,
            "company": board.name,
            "role": title,
            "locations": [loc for loc in locations if loc],
            "url": item.get("hostedUrl", ""),
            "date_posted": to_date(item.get("createdAt")),
            "term_texts": [title, categories.get("commitment", "")],
            "work_mode": WORKPLACE.get(str(item.get("workplaceType", "")).lower())
                         or guess_work_mode(*locations),
            "pay": _pay(item.get("salaryRange")),
            "category_hint": "",
        })
    return jobs
