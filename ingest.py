"""Load a reviewed manifest and local text snapshots; no network fetches."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from search import ROLES, index, retrieve

MAX_BYTES = 30_000
REUSE_LABELS = {"synthetic", "open-government", "public-domain", "permission-granted"}

def load_manifest(manifest):
    manifest = Path(manifest)
    root = manifest.resolve().parent
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries or len(entries) > 100:
        raise ValueError("manifest must contain 1–100 entries")
    docs, citations = [], {}
    for row in entries:
        ref, title, role = (row[key] for key in ("ref", "title", "role"))
        if not re.fullmatch(r"[A-Z]{3}-\d{3}", ref) or ref in citations:
            raise ValueError("invalid or duplicate reference")
        if role not in ROLES or not isinstance(title, str) or not title.strip():
            raise ValueError(f"{ref}: invalid title or audience")
        source = row["source"]
        parsed = urlsplit(source)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError(f"{ref}: source must be an HTTPS URL without credentials")
        if row["reuse"] not in REUSE_LABELS:
            raise ValueError(f"{ref}: snapshot reuse must be reviewed")
        file = (root / row["file"]).resolve()
        if not file.is_relative_to(root) or file.suffix.lower() not in {".md", ".txt"}:
            raise ValueError(f"{ref}: snapshot must be local text inside the corpus")
        with file.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if not raw or len(raw) > MAX_BYTES:
            raise ValueError(f"{ref}: invalid snapshot size")
        digest = hashlib.sha256(raw).hexdigest()
        if digest != row["sha256"]:
            raise ValueError(f"{ref}: snapshot hash mismatch")
        body = raw.decode("utf-8").strip()
        if not body:
            raise ValueError(f"{ref}: blank snapshot")
        docs.append((ref, title, body, role))
        citations[ref] = {"source_url": source, "snapshot_sha256": digest, "reuse": row["reuse"]}
    return docs, citations

def query_manifest(manifest, question, role="public"):
    docs, citations = load_manifest(manifest)
    with index(docs) as db:
        return [{**hit, **citations[hit["ref"]]} for hit in retrieve(db, question, role)]

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("question")
    parser.add_argument("--role", choices=ROLES, default="public")
    args = parser.parse_args()
    hits = query_manifest(args.manifest, args.question, args.role)
    print(json.dumps({"status": "evidence" if hits else "abstain", "evidence": hits}, indent=2))
