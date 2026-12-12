"""Reproducible source-review scenarios using the same fee policy as Ask CivicLens."""
from dataclasses import replace

from fees import ROWS, lookup

SCHEDULE, FORM, ARCHIVE, _ = ROWS
SERVICE = SCHEDULE.service
CASES = (
    ("current", "Current vs. archived", 2026, (ARCHIVE, SCHEDULE, FORM),
     "An older form is easy to find. Does it apply to the question?"),
    ("conflict", "Two current sources disagree", 2026,
     (ARCHIVE, SCHEDULE, replace(FORM, cents=16200)),
     "The linked form was updated independently and no longer matches the schedule."),
    ("missing", "No approved schedule", 2026, (ARCHIVE, FORM),
     "A matching form is available, but the governing schedule is missing."),
    ("future", "Future version not yet in effect", 2026,
     (replace(SCHEDULE, year=2027, cents=16500,
              source="https://municipality.example/fees/2027"), SCHEDULE, FORM),
     "The newer schedule is already published, but the request is for 2026."),
)

REASONS = {
    "no_effective_schedule_row": "No approved schedule row applies. Route to a human reviewer.",
    "current_sources_disagree": "The applicable sources give different amounts. Route to a human reviewer.",
}

def review_cases():
    cases = []
    for key, title, year, rows, brief in CASES:
        result = lookup(SERVICE, year, rows)
        supported = result["status"] == "evidence"
        sources = []
        for row in rows:
            if not row.active:
                state, detail = "Excluded", "Archived; not an active source."
            elif row.year != year:
                state, detail = "Excluded", f"Applies to {row.year}, not {year}."
            elif result.get("reason") == "current_sources_disagree":
                state, detail = "Conflicting", "Applicable, but the current amounts disagree."
            elif not supported:
                state, detail = "Not sufficient", "Current form, but no governing schedule."
            elif row.approval == "schedule":
                state, detail = "Governing", "Approved schedule row for the requested year."
            else:
                state, detail = "Corroborating", "Applicable linked form agrees with the schedule."
            sources.append(dict(kind=row.approval, year=row.year, cents=row.cents,
                                locator=row.locator, url=row.source, state=state, detail=detail))
        cases.append(dict(id=key, title=title, year=year, brief=brief, sources=sources,
                          status=result["status"], cents=result.get("fixture_cents"),
                          reason=("The governing schedule and linked form agree."
                                  if supported else REASONS[result["reason"]])))
    return {"scope": "Fixed fictional fee scenarios; separate from the release evaluation.", "cases": cases}
