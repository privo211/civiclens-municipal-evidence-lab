import subprocess
import unittest

from grounded import answer

class EvidenceStub:
    def __init__(self, found=True):
        self.found = found

    def evidence(self, query, *, role, k):
        return [{"ref": "BLD-101", "body": "A site plan and project drawings are required.",
                 "source_url": "https://municipality.example/deck", "snapshot_sha256": "a"*64}] if self.found else []

class GroundedTests(unittest.TestCase):
    def test_only_source_quote_leaves_the_model_boundary(self):
        hit = answer(EvidenceStub(), lambda q, p: 1, "What is required?")
        self.assertEqual(hit["citation"]["quote"], "A site plan and project drawings are required.")

    def test_no_evidence_skips_model(self):
        hit = answer(EvidenceStub(False), lambda *args: self.fail("model called"), "Missing")
        self.assertEqual(hit["reason"], "no_evidence")

    def test_rejects_even_plausible_unvalidated_model_output(self):
        for output in (True, "1", 8, "A made-up permit fee.", None):
            with self.subTest(output=output):
                hit = answer(EvidenceStub(), lambda q, p: output, "What is required?")
                self.assertEqual(hit["reason"], "invalid_selection")

    def test_model_can_abstain_and_timeout_is_safe(self):
        self.assertEqual(answer(EvidenceStub(), lambda *args: 0, "Unrelated")["reason"], "model_abstained")
        def timeout(*args):
            raise subprocess.TimeoutExpired("test", 20)
        self.assertEqual(answer(EvidenceStub(), timeout, "What is required?")["reason"], "model_unavailable")
