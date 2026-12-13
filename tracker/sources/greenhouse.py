"""Greenhouse public job board API.

Docs: https://developers.greenhouse.io/job-board.html
GET https://boards-api.greenhouse.io/v1/boards/{slug}/jobs
"""

from urllib.parse import quote

from .. import http
from ..config import to_date
from ..filters import guess_work_mode

API = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"


def fetch(board):
    data = http.get_json(API.format(slug=quote(board.slug, safe="")))
    jobs = []
    for item in data.get("jobs", []):
        location = (item.get("location") or {}).get("name", "")
        offices = [o.get("location") or o.get("name", "") for o in item.get("offices", [])]
        locations = [location] + [o for o in offices if o and o != location]
        jobs.append({
            "id": f"{board.key}:{item['id']}",
            "source": "greenhouse",
            "board": board.key,
            "company": board.name,
            "role": item.get("title", "").strip(),
            "locations": [loc for loc in locations if loc],
            "url": item.get("absolute_url", ""),
            "date_posted": to_date(item.get("first_published") or item.get("updated_at")),
            "term_texts": [item.get("title", "")],
            "work_mode": guess_work_mode(location),
            "pay": "",
            "category_hint": "",
        })
    return jobs
