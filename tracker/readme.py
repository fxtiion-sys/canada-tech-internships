"""Build the tables in README.md from listings.json.

    python -m tracker.readme          # rebuild README.md
    python -m tracker.readme --check  # only validate listings.json
"""

import json
import re
import sys
from datetime import date

from .config import LISTINGS_FILE, README_FILE
from .filters import CATEGORIES

START_MARKER = "<!-- TABLE_START -->"
END_MARKER = "<!-- TABLE_END -->"

REQUIRED = ["id", "company", "role", "location", "category", "url", "source",
            "board", "date_posted", "date_found", "status"]


def load(path=LISTINGS_FILE):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(items, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)
        f.write("\n")


def validate(listings):
    errors, ids = [], set()
    for i, x in enumerate(listings):
        name = f"#{i + 1} ({x.get('company', '?')} – {x.get('role', '?')})"
        for field in REQUIRED:
            if not x.get(field):
                errors.append(f"{name}: missing '{field}'")
        if x.get("id") in ids:
            errors.append(f"{name}: duplicate id {x.get('id')}")
        ids.add(x.get("id"))
        if x.get("url") and not x["url"].startswith(("https://", "http://")):
            errors.append(f"{name}: url must start with https://")
        if x.get("status") not in ("open", "closed"):
            errors.append(f"{name}: status must be 'open' or 'closed'")
        if x.get("category") and x["category"] not in CATEGORIES:
            errors.append(f"{name}: category must be one of {CATEGORIES}")
        for field in ("date_posted", "date_found", "date_closed"):
            value = x.get(field)
            if value:
                try:
                    date.fromisoformat(value)
                except ValueError:
                    errors.append(f"{name}: {field} must look like 2026-12-12")
        if x.get("status") == "closed" and not x.get("date_closed"):
            errors.append(f"{name}: closed listings need date_closed")
    return errors


def cell(text):
    text = str(text or "").replace("|", "/").replace("\n", " ").strip()
    return text or "—"


# Short labels for the "Type" column so the table stays narrow.
SHORT = {
    "Software Development": "💻 Software",
    "QA & Testing": "🧪 QA",
    "Data & Databases": "📊 Data",
    "Cloud, DevOps & IT": "☁️ Cloud/IT",
    "Business Systems & Tech Analyst": "📋 Biz Systems",
    "AI & ML": "🤖 AI/ML",
}


def row(x):
    link = f"[Apply]({x['url']})" if x["status"] == "open" else "🔒"
    posted = date.fromisoformat(x["date_posted"]).strftime("%b %d")
    return "| " + " | ".join([
        cell(x["company"]), cell(x["role"]), SHORT.get(x["category"], cell(x["category"])),
        cell(x["location"]), posted, cell(x.get("term")),
        cell(x.get("work_mode")), cell(x.get("pay")), link,
    ]) + " |"


def make_tables(listings):
    """One table, newest first. Closed postings go to the bottom."""
    header = ("| Company | Role | Type | Location | Posted | Term | Mode | Pay | Apply |\n"
              "| --- | --- | --- | --- | --- | --- | --- | --- | :---: |")
    total_open = sum(1 for x in listings if x["status"] == "open")
    total_closed = len(listings) - total_open
    changes = [d for x in listings for d in (x.get("date_found"), x.get("date_closed")) if d]
    updated = max(changes) if changes else date.today().isoformat()

    counts = " · ".join(
        f"{SHORT[c]} {sum(1 for x in listings if x['category'] == c and x['status'] == 'open')}"
        for c in CATEGORIES)

    items = sorted(listings, key=lambda x: (x["date_posted"], x["id"]), reverse=True)
    items.sort(key=lambda x: x["status"] != "open")  # stable: open first, still newest first

    lines = [
        f"**{total_open} open** · {total_closed} closed in the last 30 days · "
        f"updated {date.fromisoformat(updated):%B %d, %Y}",
        "",
        counts,
        "",
    ]
    if items:
        lines.append(header)
        lines.extend(row(x) for x in items)
    else:
        lines.append("_Nothing here yet._")
    lines.append("")
    return "\n".join(lines)


def write_readme(listings, path=README_FILE):
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.S)
    if not pattern.search(text):
        raise SystemExit(f"README.md needs {START_MARKER} and {END_MARKER}")
    block = f"{START_MARKER}\n{make_tables(listings)}\n{END_MARKER}"
    path.write_text(pattern.sub(lambda _: block, text), encoding="utf-8")


def main():
    listings = load()
    errors = validate(listings)
    if errors:
        print("listings.json has problems:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    if "--check" in sys.argv:
        print(f"OK: {len(listings)} listings are valid.")
        return
    write_readme(listings)
    print(f"README.md rebuilt with {len(listings)} listings.")


if __name__ == "__main__":
    main()
