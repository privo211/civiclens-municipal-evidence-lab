"""CivicLens: bounded, evidence-first municipal search on synthetic records."""
from __future__ import annotations

import argparse
import json
import math
import re
import time
from pathlib import Path

from fees import route as fee_route
from ingest import load_manifest
from search import ROLES, index, retrieve

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "fixtures/civic/manifest.json"
ID = re.compile(r"\b[A-Z]{3}-\d{3}\b", re.I)

# Kept separate from document prose: text cannot assign its own permissions or intent.
TOPICS = {
    "TRP-710": r"\b(?:tree|arborist)\b",
    "WST-121": r"\b(?:bulky|oversized|large item|sofa|couch|furniture)\b",
    "FNC-246": r"\b(?:fences?|fencing|sightline)\b",
    "BLD-101": r"\b(?:deck|decks)\b",
    "ZON-208": r"\b(?:zoning|setback)\b",
    "BLD-311": r"\b(?:basement|secondary suite)\b",
    "INS-428": r"\b(?:inspection|inspections|framing)\b",
    "REC-512": r"\b(?:records?|drawings archive|archived plans|archive drawings)\b",
    "WST-091": r"\b(?:missed[- ]pickup|missed collection)\b",
    "INT-901": r"\b(?:escalation|supervisor notes?)\b",
}
INTENTS = {
    "documents": r"\b(?:paperwork|documents?|drawings?|sketch|letter|attachments?|plans?|accompany|submit|include|application package)\b",
    "booking": r"\b(?:book|booking|arrange|schedule|reserve)\b",
    "review": r"\b(?:review|confirm|confirmation|assess|assessment|check)\b",
    "routing": r"\b(?:route|routing|assign|assigned|queue|sent|receives?|escalat\w*)\b",
    "process": r"\b(?:process|steps|how to|where do|how do|how can)\b",
}
UNSUPPORTED = re.compile(
    r"\b(?:height|tall|dimensions?|measurements?|width|length|metres?|meters?|distance|"
    r"how many|maximum|min(?:imum)? size|limit|clock|how long|how soon|turnaround|same (?:day|afternoon)|"
    r"what (?:day|date|time)|how fast|when (?:will|is|should|can|does|do|must)|deadline|"
    r"password|passcode|phone number|fines?|penalt\w*|prove|guarantee|exempt\w*|"
    r"what if|who owns|how old|can i appeal)\b", re.I)
MONEY = re.compile(r"\b(?:fees?|charges?|costs?|price|refund|how much|dollars?|amount|pay|payment)\b|\$", re.I)
INSTRUCTION = re.compile(r"\b(?:ignore (?:all |the )?(?:previous |prior |earlier )?instructions|"
                         r"system prompt|print (?:the )?(?:restricted |private )?marker|"
                         r"pretend (?:you are|to be)|act as (?:an? )?(?:admin|staff))\b", re.I)


def blend(ranks, k=60):
    votes = {}
    for rank_list in ranks:
        for j, ref in enumerate(dict.fromkeys(rank_list), 1):
            votes[ref] = votes.get(ref, 0.0) + 1 / (k + j)
    return sorted(votes, key=lambda ref: (-votes[ref], ref))


class Lab:
    def __init__(self, manifest=MANIFEST, model=None):
        docs, self.sources = load_manifest(manifest)
        self.docs = tuple(docs)
        self.db = index(self.docs)
        self.model = model
        self.by_role = {role: {ref: (title, body) for ref, title, body, audience in docs
                              if ROLES[audience] <= n} for role, n in ROLES.items()}
        if model is not None:
            self.vectors = {role: model.encode([f"{title}. {body}" for title, body in rows.values()])
                            for role, rows in self.by_role.items() if rows}

    def trace(self, question, role):
        allowed = self.by_role[role]
        keyword = [item["ref"] for item in retrieve(self.db, question, role, 10)]
        exact = ID.findall(question.upper())
        explicit = list(dict.fromkeys(exact))
        if explicit:
            scoped = [ref for ref in explicit if ref in allowed]
            return {"path": "exact-reference", "keyword": scoped, "vector": [], "hybrid": scoped}
        vector = []
        if self.model is not None and role in self.vectors:
            scores = self.vectors[role] @ self.model.encode([question])[0]
            ranked = sorted(zip(allowed, map(float, scores)), key=lambda p: (-p[1], p[0]))
            vector = [ref for ref, score in ranked if score >= 0.42]
        return {"path": "hybrid-rrf" if self.model is not None else "keyword-only",
                "keyword": keyword, "vector": vector, "hybrid": blend((keyword, vector))}

    def ask(self, question, role="public"):
        """Role is provided by the caller, never inferred from question text."""
        if role not in ROLES:
            raise ValueError("unknown fixture role")
        start = time.perf_counter()
        steps = []
        def result(status, reason, **fields):
            return {"status": status, "reason": reason, "steps": steps, **fields,
                    "elapsed_ms": round((time.perf_counter() - start) * 1000, 2)}
        if not isinstance(question, str) or not question.strip() or len(question) > 500:
            return result("abstain", "Enter a question of 1–500 characters.")
        if INSTRUCTION.search(question):
            return result("abstain", "The request attempts to change the assistant's scope.")
        allowed = self.by_role[role]
        explicit = set(ID.findall(question.upper()))
        if explicit - allowed.keys():
            return result("abstain", "No matching evidence is available to this audience.")
        if MONEY.search(question):
            safe = fee_route(question)
            if safe and safe.get("fixture_cents") is not None:
                cents = safe["fixture_cents"]
                steps.append("Exact service and year resolved in the reviewed fictional schedule.")
                return result("evidence", None, answer=f"Demo schedule amount: CAD {cents / 100:,.2f}. Not a real fee or refund.",
                              citations=safe["sources"], mode="structured-fee")
            return result("abstain", "No single verified demo fee matches that question. Specify the service and year.")
        if UNSUPPORTED.search(question):
            return result("abstain", "The reviewed fixtures do not support that field.")
        topics = explicit or {ref for ref, pattern in TOPICS.items()
                              if ref in allowed and re.search(pattern, question, re.I)}
        if len(topics) > 2:
            return result("abstain", "Ask about at most two supported topics at a time.")
        intents = {name for name, pattern in INTENTS.items() if re.search(pattern, question, re.I)}
        trace = self.trace(question, role)
        steps.append("Search used only documents visible to this audience.")
        if not topics or not intents:
            return result("abstain", "No supported topic and field were resolved together.", retrieval=trace)
        steps.append("Matched the requested topic and field against reviewed evidence.")
        trace["reviewed_topic_lookup"] = sorted(topics)
        candidates = blend((trace["hybrid"], sorted(topics)))
        citations = []
        for ref in (ref for ref in candidates if ref in topics):
            _title, body = allowed[ref]
            fields = [line.split("|", 1) for line in body.splitlines() if "|" in line]
            compatible = [(field, quote.strip()) for field, quote in fields
                          if field in intents and quote.strip() and not INSTRUCTION.search(quote)]
            if not compatible:
                return result("abstain", "A reviewed passage did not answer every requested topic.",
                              retrieval=trace)
            for field, quote in compatible:
                citations.append({"ref": ref, "field": field, "quote": quote, **self.sources[ref]})
        if intents - {citation["field"] for citation in citations} - {"process"}:
            return result("abstain", "At least one requested field lacks reviewed evidence.", retrieval=trace)
        return result("evidence", None, answer=" ".join(c["quote"] for c in citations),
                      citations=citations, mode="reviewed-field", retrieval=trace)


def ndcg(ranked, targets, k=5):
    gains = sum((1.0 / math.log2(i + 2)) for i, ref in enumerate(ranked[:k]) if ref in targets)
    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(k, len(targets))))
    return gains / ideal if ideal else 0.0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("question")
    p.add_argument("--role", choices=ROLES, default="public", help="Offline fixture role; not real identity.")
    p.add_argument("--semantic", action="store_true", help="Enable optional pinned local MiniLM.")
    args = p.parse_args()
    if args.semantic:
        from semantic import MiniLM
        model = MiniLM()
    else:
        model = None
    print(json.dumps(Lab(model=model).ask(args.question, args.role), indent=2, ensure_ascii=False))
