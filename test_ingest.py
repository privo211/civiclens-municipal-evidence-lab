import json
import shutil
import tempfile
import unittest
from pathlib import Path

from ingest import load_manifest, query_manifest

class IngestTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "corpus"
        shutil.copytree(Path(__file__).resolve().parent / "fixtures", self.root)
        self.manifest = self.root / "manifest.json"

    def mutate(self, name, value):
        rows = json.loads(self.manifest.read_text())
        rows[0][name] = value
        self.manifest.write_text(json.dumps(rows))

    def test_cites_snapshot(self):
        hit, = query_manifest(self.manifest, "BLD-101")
        self.assertEqual(hit["source_url"], "https://municipality.example/bld-101")
        self.assertEqual(len(hit["snapshot_sha256"]), 64)

    def test_restricted_snapshot_requires_admin_fixture(self):
        self.assertEqual(query_manifest(self.manifest, "INT-901"), [])
        self.assertEqual(query_manifest(self.manifest, "INT-901", "admin")[0]["ref"], "INT-901")

    def test_modified_source_fails_closed(self):
        (self.root / "snapshots/deck.md").write_text("changed")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            load_manifest(self.manifest)

    def test_escape_and_unreviewed_reuse_are_rejected(self):
        self.mutate("file", "../outside.md")
        with self.assertRaisesRegex(ValueError, "inside the corpus"):
            load_manifest(self.manifest)
        self.mutate("reuse", "unreviewed")
        with self.assertRaisesRegex(ValueError, "reuse"):
            load_manifest(self.manifest)
