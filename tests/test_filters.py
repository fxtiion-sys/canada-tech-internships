import unittest

from tracker.filters import (categorize, classify_term, format_locations,
                             is_canadian, is_internship, is_tech, parse_duration)

START, END = (2027, 5), (2029, 2)


class LocationTest(unittest.TestCase):
    def test_canadian_places(self):
        for loc in ["Toronto, ON", "Vancouver, BC, Canada", "Remote - Canada",
                    "Montréal", "Waterloo, Ontario", "Calgary"]:
            self.assertTrue(is_canadian(loc), loc)

    def test_not_canadian(self):
        for loc in ["San Francisco, CA", "New York, NY", "Remote", "London, UK", ""]:
            self.assertFalse(is_canadian(loc), loc)

    def test_format_locations(self):
        self.assertEqual(format_locations(["Toronto, ON, Canada"]), "Toronto, ON")
        self.assertEqual(format_locations(["Toronto, ON", "Ottawa, ON", "Calgary, AB"]),
                         "Toronto, ON / Ottawa, ON +1 more")


class RoleTest(unittest.TestCase):
    def test_internships(self):
        self.assertTrue(is_internship("Software Developer Co-op"))
        self.assertTrue(is_internship("Backend Engineering Intern"))
        self.assertFalse(is_internship("Senior Software Engineer"))
        self.assertFalse(is_internship("PhD Research Intern"))

    def test_tech(self):
        self.assertTrue(is_tech("Software Engineer Intern"))
        self.assertTrue(is_tech("IT Support Co-op"))
        self.assertTrue(is_tech("QA Automation Intern"))
        self.assertFalse(is_tech("Marketing Intern"))
        self.assertFalse(is_tech("Mechanical Engineering Co-op"))

    def test_categorize(self):
        self.assertEqual(categorize("Software Developer in Test Intern"), "QA & Testing")
        self.assertEqual(categorize("Backend Developer Co-op"), "Software Development")
        self.assertEqual(categorize("Software Developer – AI Co-op"), "Software Development")
        self.assertEqual(categorize("Firmware Engineer Intern"), "Software Development")
        self.assertEqual(categorize("DevOps Intern"), "Cloud, DevOps & IT")
        self.assertEqual(categorize("IT Analyst Co-op"), "Cloud, DevOps & IT")
        self.assertEqual(categorize("Data Analyst Intern"), "Data & Databases")
        self.assertEqual(categorize("Business Systems Analyst Co-op"), "Business Systems & Tech Analyst")
        self.assertEqual(categorize("HRIS & Data Analytics Co-op"), "Business Systems & Tech Analyst")
        self.assertEqual(categorize("Machine Learning Engineer Intern"), "AI & ML")
        self.assertEqual(categorize("Research Intern", hint="AI & ML"), "AI & ML")

    def test_embedded_counts_as_tech(self):
        self.assertTrue(is_tech("Hardware/Firmware Engineering Intern"))
        self.assertTrue(is_tech("Embedded Software Co-op"))
        self.assertFalse(is_tech("Hardware Engineer Co-op"))


class TermTest(unittest.TestCase):
    def test_in_range(self):
        self.assertEqual(classify_term(["Software Intern (Summer 2027)"], START, END),
                         ("Summer 2027", True))
        self.assertEqual(classify_term(["Winter 2029"], START, END), ("Winter 2029", True))

    def test_out_of_range(self):
        self.assertEqual(classify_term(["Intern - Summer 2026"], START, END)[1], False)
        self.assertEqual(classify_term(["Intern - Summer 2029"], START, END)[1], False)

    def test_month_names(self):
        self.assertEqual(classify_term(["Co-op starting January 2028"], START, END),
                         ("Winter 2028", True))

    def test_year_only(self):
        self.assertEqual(classify_term(["2027 Software Intern"], START, END)[1], True)
        self.assertEqual(classify_term(["2026 Software Intern"], START, END)[1], False)

    def test_unknown_is_kept(self):
        self.assertEqual(classify_term(["Software Intern"], START, END), ("", None))

    def test_duration(self):
        self.assertEqual(parse_duration("12-16 month co-op"), "12–16 mo")
        self.assertEqual(parse_duration("4 months"), "4 mo")
        label, fits = classify_term(["Summer 2027, 8 months"], START, END)
        self.assertEqual(label, "Summer 2027 · 8 mo")


if __name__ == "__main__":
    unittest.main()
