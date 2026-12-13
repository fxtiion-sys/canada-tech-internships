"""Community data from SimplifyJobs' internship repo (credited in the README).

Only active, visible postings are returned. A posting that turns inactive or
disappears is closed by the merge step.
"""

from .. import http
from ..config import to_date
import re

from ..filters import EMBEDDED_RE, guess_work_mode

SOFTWARE_WORD_RE = re.compile(r"\b(software|developer)\b", re.I)

# Simplify category -> fallback category when the title gives no hint.
KEEP_CATEGORIES = {"Software": "Software Development", "AI/ML/Data": "AI & ML"}


def _keep(item):
    category = item.get("category")
    if category in KEEP_CATEGORIES:
        return True
    # From "Hardware", keep only software roles (embedded, firmware, software, developer).
    title = item.get("title", "")
    return category == "Hardware" and bool(EMBEDDED_RE.search(title) or SOFTWARE_WORD_RE.search(title))


def fetch(url):
    data = http.get_json(url, timeout=60)
    jobs = []
    for item in data:
        if not item.get("active") or not item.get("is_visible", True):
            continue
        if not _keep(item):
            continue
        degrees = item.get("degrees") or []
        if degrees and "Bachelor's" not in degrees:
            continue  # Master's / PhD only
        locations = item.get("locations") or []
        jobs.append({
            "id": f"simplify:{item['id']}",
            "source": "simplify",
            "board": "simplify",
            "company": item.get("company_name", "").strip(),
            "role": item.get("title", "").strip(),
            "locations": locations,
            "url": item.get("url", ""),
            "date_posted": to_date(item.get("date_posted")),
            "term_texts": list(item.get("terms") or []) + [item.get("title", "")],
            "work_mode": guess_work_mode(*locations),
            "pay": "",
            "category_hint": KEEP_CATEGORIES.get(item["category"], "Software Development"),
            "trusted_intern": True,  # every Simplify row is an internship
        })
    return jobs
