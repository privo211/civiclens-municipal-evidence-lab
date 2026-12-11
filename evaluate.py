"""Small hand-labeled regression suite; not a real-world quality estimate."""
import json
import math
import statistics
import time
from search import index, retrieve

CASES = (
    ("What is needed for deck drawings?", "public", {"BLD-101"}),
    ("site plan drawings", "public", {"BLD-101"}),
    ("how much for a deck permit", "public", {"FEE-303"}),
    ("FEE-303", "public", {"FEE-303"}),
    ("fee 120", "public", {"FEE-303"}),
    ("setback review", "public", {"ZON-208"}),
    ("Can I check distance from the lot line?", "public", {"ZON-208"}),
    ("BLD-101 ZON-208", "public", {"BLD-101", "ZON-208"}),
    ("deck", "public", {"BLD-101", "FEE-303"}),
    ("INT-901", "public", set()),
    ("INT-901 FEE-303", "staff", {"FEE-303"}),
    ("INT-901", "admin", {"INT-901"}),
    ("staff routing", "public", set()),
    ("deck routing", "staff", {"INT-404"}),
    ("meteorite liability", "public", set()),
    ("what is the cancellation refund", "public", set()),
)

def run(k=3, mode="keyword", engine=None):
    db = index()
    if mode != "keyword" and engine is None:
        raise ValueError("local semantic runtime is required")
    rows = []
    elapsed = []
    for question, role, expected in CASES:
        start = time.perf_counter_ns()
        found = ([hit["ref"] for hit in retrieve(db, question, role, k)] if mode == "keyword"
                 else engine.search(question, role, mode, k))
        elapsed.append((time.perf_counter_ns() - start) / 1e6)
        relevance = [int(ref in expected) for ref in found]
        hits = sum(relevance)
        recall = hits / len(expected) if expected else None
        rr = next((1 / rank for rank, rel in enumerate(relevance, 1) if rel), 0.0)
        ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(k, len(expected)) + 1))
        dcg = sum(rel / math.log2(rank + 1) for rank, rel in enumerate(relevance, 1))
        rows.append({"question": question, "role": role, "expected": sorted(expected), "retrieved": found,
                     "recall": recall, "reciprocal_rank": rr if expected else None,
                     "ndcg": dcg / ideal if ideal else None, "abstained": not found})
    applicable = [r for r in rows if r["expected"]]
    absent = [r for r in rows if not r["expected"]]
    return {"scope": "synthetic development fixtures; no held-out evaluation", "mode": mode, "cases": len(rows), "k": k,
            "mean_recall": statistics.mean(r["recall"] for r in applicable),
            "mrr": statistics.mean(r["reciprocal_rank"] for r in applicable),
            "ndcg": statistics.mean(r["ndcg"] for r in applicable),
            "abstained_when_no_relevant": sum(r["abstained"] for r in absent), "no_relevant_cases": len(absent),
            "incorrect_abstentions": sum(r["abstained"] for r in applicable),
            "median_query_ms": round(statistics.median(elapsed), 4), "details": rows}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
