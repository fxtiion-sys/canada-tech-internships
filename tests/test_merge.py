import unittest
from datetime import date

from tracker.config import Settings
from tracker.merge import TooManyClosed, dedupe, merge, select
from tracker.readme import make_tables, validate

SETTINGS = Settings()
TODAY = date(2026, 12, 12)


def job(**changes):
    item = {
        "id": "greenhouse:exampleco:1", "source": "greenhouse",
        "board": "greenhouse:exampleco", "company": "Example Co",
        "role": "Software Engineer Intern", "locations": ["Toronto, ON"],
        "url": "https://example.com/jobs/1", "date_posted": "2026-12-01",
        "term_texts": ["Software Engineer Intern - Summer 2027"],
        "work_mode": "Hybrid", "pay": "", "category_hint": "",
    }
    item.update(changes)
    return item


def listing(**changes):
    c = select(job(), SETTINGS)
    c.update(date_found="2026-12-01", status="open", date_closed=None)
    c.update(changes)
    return c


class SelectTest(unittest.TestCase):
    def test_good_job(self):
        c = select(job(), SETTINGS)
        self.assertEqual(c["term"], "Summer 2027")
        self.assertEqual(c["category"], "Software Development")

    def test_rejects(self):
        self.assertIsNone(select(job(locations=["Seattle, WA"]), SETTINGS))
        self.assertIsNone(select(job(role="Software Engineer"), SETTINGS))
        self.assertIsNone(select(job(role="Marketing Intern"), SETTINGS))
        self.assertIsNone(select(job(term_texts=["Summer 2026"]), SETTINGS))

    def test_simplify_rows_do_not_need_intern_word(self):
        j = job(id="simplify:1", source="simplify", board="simplify",
                role="Software Engineer", trusted_intern=True)
        self.assertIsNotNone(select(j, SETTINGS))

    def test_only_canadian_locations_shown(self):
        c = select(job(locations=["New York, NY", "Toronto, ON"]), SETTINGS)
        self.assertEqual(c["location"], "Toronto, ON")


class DedupeTest(unittest.TestCase):
    def test_company_board_beats_simplify(self):
        board = select(job(), SETTINGS)
        simp = select(job(id="simplify:9", source="simplify", board="simplify",
                          url="https://example.com/jobs/1?utm_source=simplify"), SETTINGS)
        kept = dedupe([simp, board])
        self.assertEqual([k["source"] for k in kept], ["greenhouse"])


class MergeTest(unittest.TestCase):
    ok = {"greenhouse:exampleco", "simplify"}

    def run_merge(self, existing, candidates, ok=None, today=TODAY):
        return merge(existing, candidates, ok if ok is not None else self.ok, today, SETTINGS)

    def test_new_posting_added(self):
        result, _, stats = self.run_merge([], [select(job(), SETTINGS)])
        self.assertEqual(stats["added"], 1)
        self.assertEqual(result[0]["status"], "open")
        self.assertEqual(result[0]["date_found"], "2026-12-12")

    def test_missing_posting_closed(self):
        result, _, stats = self.run_merge([listing()], [])
        self.assertEqual(stats["closed"], 1)
        self.assertEqual(result[0]["status"], "closed")
        self.assertEqual(result[0]["date_closed"], "2026-12-12")

    def test_failed_board_does_not_close(self):
        result, _, stats = self.run_merge([listing()], [], ok=set())
        self.assertEqual(stats["closed"], 0)
        self.assertEqual(result[0]["status"], "open")

    def test_reopen(self):
        closed = listing(status="closed", date_closed="2026-12-10")
        result, _, stats = self.run_merge([closed], [select(job(), SETTINGS)])
        self.assertEqual(stats["reopened"], 1)
        self.assertEqual(result[0]["status"], "open")
        self.assertIsNone(result[0]["date_closed"])
        self.assertEqual(result[0]["date_found"], "2026-12-01")

    def test_manual_untouched(self):
        manual = listing(id="manual:1", source="manual", board="manual", role="Hand Made Intern")
        result, _, stats = self.run_merge([manual], [])
        self.assertEqual(result[0]["status"], "open")
        self.assertEqual(stats["closed"], 0)

    def test_archive_after_30_days(self):
        old = listing(status="closed", date_closed="2026-11-01")
        result, archived, stats = self.run_merge([old], [], ok=set())
        self.assertEqual(result, [])
        self.assertEqual(len(archived), 1)
        self.assertEqual(stats["archived"], 1)

    def test_safety_stop(self):
        many = [listing(id=f"greenhouse:exampleco:{i}", url=f"https://e.com/{i}",
                        role=f"Software Intern {i}") for i in range(30)]
        with self.assertRaises(TooManyClosed):
            self.run_merge(many, [])

    def test_simplify_upgraded_to_company_board(self):
        simp = listing(id="simplify:9", source="simplify", board="simplify")
        result, _, stats = self.run_merge([simp], [select(job(), SETTINGS)])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["source"], "greenhouse")
        self.assertEqual(stats["added"], 0)

    def test_output_passes_validation_and_renders(self):
        result, _, _ = self.run_merge([listing(id="greenhouse:exampleco:old",
                                               url="https://e.com/old", role="QA Intern")],
                                      [select(job(), SETTINGS)])
        self.assertEqual(validate(result), [])
        table = make_tables(result)
        self.assertIn("🔒", table)
        self.assertIn("[Apply](https://example.com/jobs/1)", table)


if __name__ == "__main__":
    unittest.main()
