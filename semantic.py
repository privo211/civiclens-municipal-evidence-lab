"""Local ONNX embeddings and hybrid search over the synthetic fixtures."""
import hashlib
import re
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from search import DOCS, ROLES, index, retrieve
from ingest import load_manifest

ROOT = Path(__file__).resolve().parent
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"

class MiniLM:
    def __init__(self, folder=ROOT / ".models"):
        self.model_file = folder / "model.onnx"
        ort.disable_telemetry_events()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        self.session = ort.InferenceSession(str(self.model_file), sess_options=options, providers=["CPUExecutionProvider"])
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding()

    def encode(self, sentences):
        rows = self.tokenizer.encode_batch(sentences)
        mask = np.asarray([r.attention_mask for r in rows], dtype=np.int64)
        feeds = {"input_ids": np.asarray([r.ids for r in rows], dtype=np.int64),
                 "attention_mask": mask,
                 "token_type_ids": np.asarray([r.type_ids for r in rows], dtype=np.int64)}
        hidden = self.session.run(None, {k: feeds[k] for k in (i.name for i in self.session.get_inputs())})[0]
        mean = (hidden * mask[:, :, None]).sum(axis=1) / np.maximum(mask.sum(axis=1)[:, None], 1)
        return mean / np.maximum(np.linalg.norm(mean, axis=1)[:, None], 1e-12)

class Hybrid:
    def __init__(self, model, docs=DOCS, citations=None):
        self.model = model
        docs = tuple(docs)
        self.citations = dict(citations or {})
        self.db = index(docs)
        self.role_docs = {role: [d for d in docs if ROLES[d[3]] <= scope] for role, scope in ROLES.items()}
        self.role_vectors = {role: model.encode([f"{title}. {body}" for _, title, body, _ in docs])
                             for role, docs in self.role_docs.items() if docs}

    @classmethod
    def from_manifest(cls, model, manifest):
        docs, citations = load_manifest(manifest)
        return cls(model, docs, citations)

    def evidence(self, query, role="public", mode="hybrid", k=3):
        refs = self.search(query, role, mode, k)
        allowed = {ref: (title, body) for ref, title, body, _ in self.role_docs[role]}
        return [
            {"ref": ref, "title": allowed[ref][0], "body": allowed[ref][1],
             **self.citations.get(ref, {})}
            for ref in refs
        ]

    def diagnostic(self, query, role="public", min_cosine=0.42):
        """Internal diagnostic: score only documents visible to the simulated audience."""
        if role not in ROLES:
            raise ValueError("invalid role")
        exact = bool(re.search(r"\b[A-Z]{3}-\d{3}\b", query.upper()))
        keyword = [hit["ref"] for hit in retrieve(self.db, query, role, 5)]
        if exact:
            return {"path": "exact-id", "keyword": keyword, "vector": []}
        scores = (self.role_vectors[role] @ self.model.encode([query])[0]
                  if role in self.role_vectors else [])
        ranked = sorted(((doc[0], float(score)) for doc, score in zip(self.role_docs[role], scores)),
                        key=lambda item: (-item[1], item[0]))
        return {"path": "hybrid", "keyword": keyword, "cosine_floor": min_cosine,
                "vector": [{"ref": ref, "cosine": round(score, 6), "eligible": score >= min_cosine}
                           for ref, score in ranked]}

    def search(self, query, role, mode="hybrid", k=3, min_cosine=0.42):
        if role not in ROLES or not 1 <= k <= 10 or mode not in {"keyword", "vector", "hybrid"}:
            raise ValueError("invalid role, mode or result limit")
        keywords = [row["ref"] for row in retrieve(self.db, query, role, max(k, 5))]
        # An explicit identifier does not fall back to a guess if inaccessible or unknown.
        if re.search(r"\b[A-Z]{3}-\d{3}\b", query.upper()) or mode == "keyword" or role not in self.role_vectors:
            return keywords[:k]
        scores = self.role_vectors[role] @ self.model.encode([query])[0]
        vectors = sorted(((self.role_docs[role][i][0], float(s)) for i, s in enumerate(scores) if s >= min_cosine),
                         key=lambda entry: (-entry[1], entry[0]))
        if mode == "vector":
            return [ref for ref, _ in vectors[:k]]
        rrf = {}
        for refs in (keywords, [ref for ref, _ in vectors]):
            for rank, ref in enumerate(refs, start=1):
                rrf[ref] = rrf.get(ref, 0.0) + 1 / (60 + rank)
        return sorted(rrf, key=lambda ref: (-rrf[ref], ref))[:k]


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("question")
    parser.add_argument("--role", choices=ROLES, default="public")
    parser.add_argument("--mode", choices=("keyword", "vector", "hybrid"), default="hybrid")
    args = parser.parse_args()
    evidence = Hybrid.from_manifest(MiniLM(), args.manifest).evidence(args.question, args.role, args.mode)
    print(json.dumps({"status": "evidence" if evidence else "abstain", "evidence": evidence}, indent=2))
