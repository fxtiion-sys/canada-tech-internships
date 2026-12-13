"""Each source module turns one data feed into a list of normalized jobs.

A normalized job is a dict with these keys:
    id, source, board, company, role, locations (list), url,
    date_posted, term_texts (list), work_mode, pay, category_hint
"""

from . import ashby, greenhouse, lever, simplify

FETCHERS = {
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
    "ashby": ashby.fetch,
}

__all__ = ["FETCHERS", "simplify"]
