from dataclasses import replace
import unittest

from fees import ROWS, lookup, route
from grounded import answer

class FeeRoutingTests(unittest.TestCase):
    def test_exact_service_and_agreeing_current_sources(self):
        hit = route("What is the 2026 fee for the zoning letter?")
        self.assertEqual(hit["fixture_cents"], 15700)
        self.assertEqual(len(hit["sources"]), 2)
        self.assertFalse(any("archive" in source["url"] for source in hit["sources"]))

    def test_current_conflict_abstains_with_trace(self):
        conflict = (ROWS[0], replace(ROWS[1], cents=14400), *ROWS[2:])
        result = lookup("zoning-letter", 2026, conflict)
        self.assertEqual(result["reason"], "current_sources_disagree")
        self.assertEqual(len(result["sources"]), 2)
        self.assertNotIn("fixture_cents", result)

    def test_refund_fee_is_not_a_refund_total(self):
        hit = route("What is the minimum building permit refund fee in 2026?")
        self.assertEqual(hit["service"], "refund-minimum-fee")
        self.assertEqual(hit["fixture_cents"], 9700)
        self.assertEqual(route("What refund will I receive in 2026?")["status"], "abstain")

    def test_missing_year_or_property_scope(self):
        self.assertEqual(route("How much will my 2026 deck permit cost?")["status"], "abstain")
        self.assertEqual(route("What is the zoning letter fee?")["reason"], "specify_one_effective_year")
        self.assertEqual(route("What is the 2025 zoning letter fee?")["reason"], "no_effective_schedule_row")

    def test_known_regression_never_reaches_the_model(self):
        hit = answer(None, lambda *a: self.fail("should not run"), "What is the 2026 fee for BLD-101?")
        self.assertEqual(hit["reason"], "no_exact_fee_service_or_missing_inputs")
