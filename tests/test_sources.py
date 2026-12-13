"""Source tests use fake API responses, so they never touch the network."""

import unittest
from unittest import mock

from tracker.config import Board
from tracker.sources import ashby, greenhouse, lever, simplify

GREENHOUSE = {"jobs": [{
    "id": 111, "title": "Software Engineer Intern (Summer 2027)",
    "location": {"name": "Toronto, ON"},
    "absolute_url": "https://job-boards.greenhouse.io/exampleco/jobs/111",
    "first_published": "2026-12-01T10:00:00-05:00",
}]}

LEVER = [{
    "id": "abc", "text": "Backend Developer Co-op",
    "categories": {"location": "Waterloo, ON", "commitment": "Co-op 8 months",
                   "allLocations": ["Waterloo, ON"]},
    "hostedUrl": "https://jobs.lever.co/exampleco/abc",
    "createdAt": 1764950400000, "workplaceType": "hybrid",
    "salaryRange": {"min": 25, "max": 30, "currency": "CAD", "interval": "per-hour-wage"},
}]

ASHBY = {"jobs": [
    {"id": "x1", "title": "Data Intern", "location": "Vancouver, BC",
     "secondaryLocations": [{"location": "Remote - Canada"}],
     "workplaceType": "Remote", "publishedAt": "2026-12-05T00:00:00Z",
     "jobUrl": "https://jobs.ashbyhq.com/exampleco/x1", "isListed": True,
     "compensation": {"compensationTierSummary": "CA$30/hr"}},
    {"id": "x2", "title": "Hidden", "location": "Toronto", "isListed": False,
     "jobUrl": "https://jobs.ashbyhq.com/exampleco/x2"},
]}

SIMPLIFY = [
    {"id": "s1", "company_name": "ShopCo", "title": "Software Engineer Intern",
     "active": True, "is_visible": True, "category": "Software",
     "terms": ["Summer 2027"], "date_posted": 1764950400,
     "url": "https://shopco.com/jobs/1", "locations": ["Toronto, ON"], "degrees": ["Bachelor's"]},
    {"id": "s2", "company_name": "OldCo", "title": "Intern", "active": False,
     "is_visible": True, "category": "Software", "terms": ["Summer 2027"],
     "url": "https://old.com", "locations": ["Toronto, ON"]},
    {"id": "s3", "company_name": "ChipCo", "title": "Hardware Intern", "active": True,
     "is_visible": True, "category": "Hardware", "terms": ["Summer 2027"],
     "url": "https://chip.com", "locations": ["Ottawa, ON"]},
    {"id": "s5", "company_name": "ChipCo", "title": "Embedded Software Engineer Intern",
     "active": True, "is_visible": True, "category": "Hardware", "terms": ["Summer 2027"],
     "url": "https://chip.com/2", "locations": ["Ottawa, ON"]},
    {"id": "s4", "company_name": "LabCo", "title": "Research Intern", "active": True,
     "is_visible": True, "category": "AI/ML/Data", "terms": ["Summer 2027"],
     "url": "https://lab.com", "locations": ["Toronto, ON"], "degrees": ["PhD"]},
]


class SourceTest(unittest.TestCase):
    def test_greenhouse(self):
        with mock.patch("tracker.http.get_json", return_value=GREENHOUSE):
            jobs = greenhouse.fetch(Board("Example Co", "greenhouse", "exampleco"))
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "greenhouse:exampleco:111")
        self.assertEqual(jobs[0]["date_posted"], "2026-12-01")
        self.assertEqual(jobs[0]["locations"], ["Toronto, ON"])

    def test_lever(self):
        with mock.patch("tracker.http.get_json", return_value=LEVER):
            jobs = lever.fetch(Board("Example Co", "lever", "exampleco"))
        self.assertEqual(jobs[0]["work_mode"], "Hybrid")
        self.assertEqual(jobs[0]["pay"], "CA$25–30/hr")
        self.assertIn("Co-op 8 months", jobs[0]["term_texts"])

    def test_ashby_skips_unlisted(self):
        with mock.patch("tracker.http.get_json", return_value=ASHBY):
            jobs = ashby.fetch(Board("Example Co", "ashby", "exampleco"))
        self.assertEqual([j["id"] for j in jobs], ["ashby:exampleco:x1"])
        self.assertEqual(jobs[0]["locations"], ["Vancouver, BC", "Remote - Canada"])
        self.assertEqual(jobs[0]["pay"], "CA$30/hr")

    def test_ashby_slug_with_spaces_is_encoded(self):
        with mock.patch("tracker.http.get_json", return_value={"jobs": []}) as get:
            ashby.fetch(Board("Superhuman", "ashby", "Superhuman Platform Inc"))
        self.assertIn("Superhuman%20Platform%20Inc", get.call_args[0][0])

    def test_simplify_keeps_only_active_tech_bachelor(self):
        with mock.patch("tracker.http.get_json", return_value=SIMPLIFY):
            jobs = simplify.fetch("https://example.com/listings.json")
        self.assertEqual([j["id"] for j in jobs], ["simplify:s1", "simplify:s5"])


if __name__ == "__main__":
    unittest.main()
