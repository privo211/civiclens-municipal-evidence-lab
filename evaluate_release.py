"""Evaluate a frozen synthetic case file; no production claims or network use."""
import argparse
import csv
import json
import statistics
from pathlib import Path

from civic import Lab, ROOT, ndcg

MODES = ("keyword", "vector", "hybrid")

def cases():
    with (ROOT / "fixtures/civic/cases.tsv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def execute(lab):
    rows, retrieval = [], {mode: [] for mode in MODES}
    for item in cases():
        q, role, label = item["question"], item["role"], item["expected"]
        out = lab.ask(q, role)
        reported = sorted({c["ref"] for c in out.get("citations", []) if "ref" in c})
        expected = [] if label == "-" or label.startswith("fee:") else sorted(label.split(","))
        if label == "-":
            passed = out["status"] == "abstain"
        elif label.startswith("fee:"):
            amount = f"CAD {int(label.split(':')[1]) / 100:,.2f}"
            passed = out.get("mode") == "structured-fee" and amount in out["answer"]
        else:
            passed = out["status"] == "evidence" and reported == expected
        rows.append({"id": item["id"], "question": q, "role": role, "expected": label, "actual_refs": reported,
                     "decision": out["status"], "mode": out.get("mode"), "correct": passed, "ms": out["elapsed_ms"]})
        if not expected:
            continue
        raw = lab.trace(q, role)
        for mode in MODES:
            refs = raw[mode][:5]
            target = set(expected)
            rank = next((i for i, ref in enumerate(refs, 1) if ref in target), None)
            retrieval[mode].append((len(set(refs) & target) / len(target), 1/rank if rank else 0,
                                    ndcg(refs, target)))
    abstention = [r for r in rows if r["expected"] == "-"]
    evidence = [r for r in rows if r["expected"] != "-"]
    quality = {}
    for mode, xs in retrieval.items():
        if mode == "vector" and lab.model is None:
            continue
        if mode == "hybrid" and lab.model is None:
            continue
        quality[mode] = dict(zip(("recall_at_5", "mrr_at_5", "ndcg_at_5"),
                                  (round(statistics.mean(x), 4) for x in zip(*xs))))
    return {"scope": "Hand-labeled synthetic release cases; used to verify and refine prototype behavior, not held-out or independently verified.",
            "embedding": "local MiniLM" if lab.model is not None else "disabled",
            "total": len(rows), "correct": sum(row["correct"] for row in rows),
            "correct_abstentions": sum(r["correct"] for r in abstention), "abstention_cases": len(abstention),
            "correct_supported_decisions": sum(r["correct"] for r in evidence), "supported_cases": len(evidence),
            "latency_ms_p50_warm": round(statistics.median(r["ms"] for r in rows), 2),
            "retrieval_comparison_cases": len(retrieval["keyword"]),
            "raw_retrieval_before_reviewed_topic_lookup": quality, "cases": rows}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--semantic", action="store_true")
    args = p.parse_args()
    if args.semantic:
        from semantic import MiniLM
        model = MiniLM()
    else:
        model = None
    print(json.dumps(execute(Lab(model=model)), indent=2, ensure_ascii=False))
