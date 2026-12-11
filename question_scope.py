"""Guard narrow high-precision intents outside the prototype's source schema."""
import re

# Timing is deliberately unsupported until effective dates, durations and calendars
# are structured fields with explicit applicability, not guesses from nearby prose.
_TIMING = re.compile(
    r"\b(?:how\s+(?:long|soon)|how\s+many\s+(?:business\s+|working\s+)?"
    r"(?:days|weeks|months|hours)|what\s+(?:day|time|date)|"
    r"turnaround(?:\s+time)?|processing\s+time|deadline|"
    r"when\s+(?:is|will|does|do|can|should|must))\b", re.I,
)

def unsupported_timing(question):
    return bool(_TIMING.search(question))
