import unittest

from grounded import answer
from question_scope import unsupported_timing

class QuestionScopeTest(unittest.TestCase):
    def test_timing_disallows_exact_id_fallback(self):
        for question in ("How many business days for TRP-710?",
                         "What day of the week is WST-121?", "How soon can I book?"):
            with self.subTest(question=question):
                result = answer(None, lambda *args: self.fail("no model call"), question)
                self.assertEqual(result["reason"], "timing_not_in_reviewed_schema")

    def test_non_temporal_reference_is_not_blocked(self):
        self.assertFalse(unsupported_timing("What paperwork should I submit?"))
        self.assertFalse(unsupported_timing("Do I need to schedule oversized pickup online?"))
        self.assertFalse(unsupported_timing("What is the minimum permit refund fee in 2026?"))
