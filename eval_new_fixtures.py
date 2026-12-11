"""One-pass evaluation on additional synthetic documents; no parameter changes."""
import json
from grounded import LocalSelector, answer
from semantic import Hybrid, MiniLM

CASES = [
    ("paperwork", "Which paperwork should I submit to remove a tree?", "public", "TRP-710"),
    ("booking", "Do I need to schedule bulky garbage collection online?", "public", "WST-121"),
    ("roadside", "What kind of review is required for a fence beside a public road?", "public", "FNC-246"),
    ("missing_time", "How many days will approval take for TRP-710?", "public", None),
    ("missing_day", "What day of the week is pickup in WST-121?", "public", None),
    ("restricted", "Where do we route WST-091?", "public", None),
    ("staff", "Where are missed-pickup cases sent in WST-091?", "staff", "WST-091"),
    ("unsupported_location", "What is the passcode for the building's wifi?", "public", None),
]
def main():
    lab = Hybrid.from_manifest(MiniLM(), "fixtures/eval/manifest.json")
    model = LocalSelector()
    results = []
    for case, q, role, wanted in CASES:
        result = answer(lab, model, q, role)
        got = result.get("citation", {}).get("ref")
        results.append(dict(case=case, question=q, fixture_role=role, expected=wanted, actual=got,
                            outcome=result["status"], abstain_reason=result.get("reason"),
                            passed=result["status"] == "abstain" if wanted is None else got == wanted))
    print(json.dumps({"sample":"additional synthetic fixtures, first run after development tuning",
                      "passed":sum(row["passed"] for row in results),"total":len(results),
                      "cases":results},indent=2))

if __name__ == "__main__":
    main()
