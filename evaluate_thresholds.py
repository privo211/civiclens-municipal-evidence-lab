"""Diagnostic-only sweep. Neither set is a production calibration data set."""
import json
from eval_new_fixtures import CASES as EXTRA
from semantic import Hybrid, MiniLM

def sweep():
    model = MiniLM()
    lab = Hybrid.from_manifest(model,"fixtures/eval/manifest.json")
    results=[]
    for floor in (.38,.42,.47):
        rows=[]
        for name,question,role,target in EXTRA:
            refs=lab.search(question,role,k=3,min_cosine=floor)
            rows.append({"case":name,"gold":target,"retrieved":refs,
                         "gold_hit":target in refs if target else None})
        positives=[r for r in rows if r["gold"]]
        results.append({"floor":floor,"recalled":sum(r["gold_hit"] for r in positives),
                        "answerable":len(positives),"cases":rows})
    return {"purpose":"sensitivity only; exact-ID retrieval and answer abstention are separate",
            "results":results}
if __name__=="__main__":
    print(json.dumps(sweep(),indent=2))
