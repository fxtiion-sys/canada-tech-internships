"""Ashby public job posting API.

Docs: https://developers.ashbyhq.com/docs/public-job-posting-api
GET https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true
"""

from urllib.parse import quote

from .. import http
from ..config import to_date
from ..filters import guess_work_mode

API = "https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"

WORKPLACE = {"onsite": "On-site", "hybrid": "Hybrid", "remote": "Remote"}


def fetch(board):
    data = http.get_json(API.format(slug=quote(board.slug, safe="")))
    jobs = []
    for item in data.get("jobs", []):
        if item.get("isListed") is False:
            continue
        locations = [item.get("location", "")]
        for extra in item.get("secondaryLocations") or []:
            locations.append(extra.get("location", ""))
        title = item.get("title", "").strip()
        comp = item.get("compensation") or {}
        work_mode = WORKPLACE.get(str(item.get("workplaceType", "")).lower(), "")
        if not work_mode and item.get("isRemote"):
            work_mode = "Remote"
        jobs.append({
            "id": f"{board.key}:{item['id']}",
            "source": "ashby",
            "board": board.key,
            "company": board.name,
            "role": title,
            "locations": [loc for loc in locations if loc],
            "url": item.get("jobUrl", ""),
            "date_posted": to_date(item.get("publishedAt")),
            "term_texts": [title, item.get("employmentType", "")],
            "work_mode": work_mode or guess_work_mode(*locations),
            "pay": comp.get("compensationTierSummary") or "",
            "category_hint": "",
        })
    return jobs
