"""Deterministic exact-service fee routing for fictional development fixtures."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class FeeRow:
    service: str
    year: int
    cents: int
    source: str
    locator: str
    active: bool
    approval: str

# Deliberately not real County fees. References point only at examples.
ROWS = (
    FeeRow("zoning-letter", 2026, 15700, "https://municipality.example/fees/2026",
           "letters, zoning verification letter row", True, "schedule"),
    FeeRow("zoning-letter", 2026, 15700, "https://municipality.example/form/current",
           "page 1, fee field", True, "linked-form"),
    FeeRow("zoning-letter", 2025, 14400, "https://municipality.example/form/archive",
           "page 1, fee field", False, "archived-form"),
    FeeRow("refund-minimum-fee", 2026, 9700, "https://municipality.example/fees/2026",
           "letters, minimum refund fee row", True, "schedule"),
)

def lookup(service, year, rows=ROWS):
    evidence = [r for r in rows if r.active and r.service == service and r.year == year]
    if not any(r.approval == "schedule" for r in evidence):
        return {"status": "abstain", "reason": "no_effective_schedule_row"}
    sources = [{"url": r.source, "locator": r.locator, "source_kind": r.approval} for r in evidence]
    if len({r.cents for r in evidence}) != 1:
        return {"status": "abstain", "reason": "current_sources_disagree", "sources": sources}
    return {"status": "evidence", "mode": "exact_demo_schedule", "service": service,
            "effective_year": year, "fixture_cents": evidence[0].cents, "sources": sources,
            "limitation": "Fictional schedule fixture. Not a quote or a refund amount."}

def route(question, rows=ROWS):
    """Return None for non-fee questions; never fall through for recognized fee intents."""
    q = question.lower()
    if not re.search(r"\b(fees?|charges?|costs?|price|refund|how much)\b", q):
        return None
    years = {int(y) for y in re.findall(r"\b20[0-9]{2}\b", q)}
    if len(years) != 1:
        return {"status": "abstain", "reason": "specify_one_effective_year"}
    year = next(iter(years))
    if "refund" in q and "letter" in q:
        return {"status": "abstain", "reason": "multiple_fee_services"}
    if "refund" in q and "fee" in q and "minimum" in q:
        return lookup("refund-minimum-fee", year, rows)
    if "letter" in q and re.search(r"\b(zoning|verification|work order)\b", q) and "refund" not in q:
        return lookup("zoning-letter", year, rows)
    return {"status": "abstain", "reason": "no_exact_fee_service_or_missing_inputs"}
