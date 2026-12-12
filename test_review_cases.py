"""Tests for evidence workbench policy, data provenance and decision states."""
import unittest

from review_cases import review_cases


class ReviewCasesTests(unittest.TestCase):
    def setUp(self):
        self.cases = {c["id"]: c for c in review_cases()["cases"]}

    def test_current_schedule_ignores_archive(self):
        c = self.cases["current"]
        self.assertEqual((c["status"], c["cents"]), ("evidence", 15700))
        self.assertEqual([s["state"] for s in c["sources"]],
                         ["Excluded", "Governing", "Corroborating"])

    def test_peer_conflict_requires_human_review(self):
        c = self.cases["conflict"]
        self.assertEqual((c["status"], c["cents"]), ("abstain", None))
        self.assertEqual([s["state"] for s in c["sources"]],
                         ["Excluded", "Conflicting", "Conflicting"])

    def test_form_alone_cannot_supply_a_fee(self):
        c = self.cases["missing"]
        self.assertEqual((c["status"], c["cents"]), ("abstain", None))
        self.assertEqual(c["sources"][1]["state"], "Not sufficient")

    def test_newest_schedule_does_not_override_effective_year(self):
        c = self.cases["future"]
        self.assertEqual((c["status"], c["cents"]), ("evidence", 15700))
        self.assertEqual((c["sources"][0]["year"], c["sources"][0]["state"]),
                         (2027, "Excluded"))

    def test_public_fixtures_only(self):
        for c in self.cases.values():
            for source in c["sources"]:
                self.assertTrue(source["url"].startswith("https://municipality.example/"))
