"""Fetch every source, update listings.json / archive.json, rebuild README.md.

    python -m tracker.update
"""

import os
import sys
from concurrent.futures import ThreadPoolExecutor

from . import readme
from .config import ARCHIVE_FILE, LISTINGS_FILE, load_settings, today
from .filters import CATEGORIES, categorize
from .merge import TooManyClosed, merge, select
from .sources import FETCHERS, simplify


def fetch_all(settings):
    """Run every fetcher. Returns (jobs, ok_boards, failures)."""
    tasks = [("simplify", url, simplify.fetch) for url in settings.simplify_urls]
    tasks += [(b.key, b, FETCHERS[b.ats]) for b in settings.boards]

    jobs, ok_boards, failures = [], set(), []

    def run(task):
        key, arg, fn = task
        try:
            return key, fn(arg), None
        except Exception as e:  # one broken board must not stop the rest
            return key, None, e

    with ThreadPoolExecutor(max_workers=8) as pool:
        for key, result, error in pool.map(run, tasks):
            if error is not None:
                failures.append((key, error))
            else:
                jobs.extend(result)
                ok_boards.add(key)

    # If any Simplify file failed, do not close Simplify listings this run.
    if any(key == "simplify" for key, _ in failures):
        ok_boards.discard("simplify")
    return jobs, ok_boards, failures


def summary_text(stats, n_open, failures, n_tasks):
    lines = [
        "## Internship tracker run",
        f"- Added: {stats['added']}",
        f"- Reopened: {stats['reopened']}",
        f"- Closed: {stats['closed']}",
        f"- Archived: {stats['archived']}",
        f"- Open now: {n_open}",
        f"- Sources OK: {n_tasks - len(failures)} / {n_tasks}",
    ]
    if failures:
        lines.append("")
        lines.append("### Failed sources (check the slug in companies.toml)")
        lines += [f"- `{key}`: {str(err)[:200]}" for key, err in failures]
    return "\n".join(lines)


def main():
    settings = load_settings()
    n_tasks = len(settings.simplify_urls) + len(settings.boards)

    jobs, ok_boards, failures = fetch_all(settings)
    if not ok_boards:
        print("Every source failed. Nothing was changed.")
        for key, err in failures:
            print(f"  - {key}: {err}")
        sys.exit(1)

    candidates = [c for c in (select(j, settings) for j in jobs) if c]
    listings = readme.load(LISTINGS_FILE)
    archive = readme.load(ARCHIVE_FILE)

    # If the category list changed, relabel older rows so they still validate.
    for x in listings:
        if x.get("category") not in CATEGORIES:
            x["category"] = categorize(x["role"])

    try:
        listings, archived, stats = merge(listings, candidates, ok_boards, today(), settings)
    except TooManyClosed as e:
        print(e)
        sys.exit(1)

    if archived:
        known = {x["id"] for x in archive}
        archive = [x for x in archived if x["id"] not in known] + archive
        readme.save(archive, ARCHIVE_FILE)

    errors = readme.validate(listings)
    if errors:
        print("The new data did not pass validation. Nothing was saved:")
        for e in errors[:20]:
            print("  -", e)
        sys.exit(1)

    readme.save(listings, LISTINGS_FILE)
    readme.write_readme(listings)

    n_open = sum(1 for x in listings if x["status"] == "open")
    text = summary_text(stats, n_open, failures, n_tasks)
    print(text)
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
