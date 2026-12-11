"""Small development regression, not an independent benchmark."""
import json
from grounded import LocalSelector, answer
from semantic import Hybrid, MiniLM

CASES = (
    ("covered_paraphrase", "What paperwork should I submit to build a deck?", "public", "BLD-101"),
    ("related_but_unanswered", "What is the fee for BLD-101?", "public", None),
    ("restricted_reference", "What happens in INT-901?", "public", None),
    ("unrelated_query", "How do I change the oil in my car?", "public", None),
    ("authorized_reference", "What is the escalation note in INT-901?", "admin", "INT-901"),
)

def main():
    lab = Hybrid.from_manifest(MiniLM(), "fixtures/manifest.json")
    select = LocalSelector()
    scores = []
    for label, question, role, want in CASES:
        result = answer(lab, select, question, role)
        got = result.get("citation", {}).get("ref")
        scores.append({"case": label, "question": question, "fixture_role": role,
                       "expected_reference": want, "returned_reference": got,
                       "abstain_reason": result.get("reason"),
                       "passed": (result["status"] == "abstain" if want is None else got == want)})
    print(json.dumps({"evaluation": "synthetic development regression",
                      "passed": sum(r["passed"] for r in scores), "total": len(scores),
                      "cases": scores}, indent=2))

if __name__ == "__main__":
    main()
