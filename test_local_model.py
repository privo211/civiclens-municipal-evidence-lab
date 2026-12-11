"""Smoke tests for the verified local runtime. No model downloads in tests."""
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
READY = (all(importlib.util.find_spec(name) is not None for name in
             ("numpy", "onnxruntime", "tokenizers"))
         and all((HERE / ".models" / name).is_file() for name in ("model.onnx", "tokenizer.json")))

@unittest.skipUnless(READY, "optional local MiniLM runtime and weights not installed")
class HybridManifestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from semantic import Hybrid, MiniLM
        cls.build = Hybrid.from_manifest(MiniLM(), HERE / "fixtures" / "manifest.json")

    def test_paraphrase_returns_reviewed_citation(self):
        hit, = self.build.evidence("what paperwork should I submit to build a deck?")
        self.assertEqual(hit["ref"], "BLD-101")
        self.assertEqual(hit["source_url"], "https://municipality.example/bld-101")
        self.assertEqual(len(hit["snapshot_sha256"]), 64)

    def test_restricted_and_missing_references_do_not_fall_back(self):
        for mode in ("keyword", "vector", "hybrid"):
            self.assertEqual(self.build.evidence("INT-901", mode=mode), [])
            self.assertEqual(self.build.evidence("ZZZ-000", mode=mode), [])
            hit, = self.build.evidence("INT-901", role="admin", mode=mode)
            self.assertEqual(hit["ref"], "INT-901")

    def test_diagnostics_do_not_reveal_restricted_ids_or_score_exact_id_misses(self):
        trace = self.build.diagnostic("Tell me about escalation notes")
        self.assertNotIn("INT-901", [result["ref"] for result in trace["vector"]])
        self.assertEqual(self.build.diagnostic("INT-901"), {
            "path": "exact-id", "keyword": [], "vector": []
        })
