"""Private synthetic municipal retrieval baseline. No network or model calls."""
import argparse
import hashlib
import json
import re
import sqlite3
from pathlib import Path

ROLES = {"public": 0, "staff": 1, "admin": 2}
DOCS = (
    ("BLD-101", "Building permit intake", "A site plan and project drawings are required for deck permit intake.", "public"),
    ("ZON-208", "Zoning confirmation", "A property owner can request a setback review before submitting a permit.", "public"),
    ("FEE-303", "Permit fee reference", "Example deck permit intake fee is 120 fictional dollars.", "public"),
    ("INT-404", "Staff routing", "Deck applications are assigned to the building intake queue.", "staff"),
    ("INT-901", "Supervisor notes", "Deck review escalation marker FICTITIOUS-RESTRICTED-91.", "admin"),
)

def index(docs=DOCS):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    for n in ROLES.values():
        # Separate audience indexes: restricted text does not affect public ranking.
        db.execute(f"CREATE VIRTUAL TABLE audience{n} USING fts5(ref, title, body, digest UNINDEXED)")
        for ref, title, body, role in docs:
            if ROLES[role] <= n:
                digest = hashlib.sha256(json.dumps([ref, title, body, role]).encode()).hexdigest()
                db.execute(f"INSERT INTO audience{n} VALUES (?, ?, ?, ?)", (ref, title, body, digest))
    return db

def retrieve(db, question, role, limit=3):
    if role not in ROLES or not 1 <= limit <= 10:
        raise ValueError("invalid role or limit")
    table = f"audience{ROLES[role]}"
    exact = set(re.findall(r"\b[A-Z]{3}-\d{3}\b", question.upper()))
    if exact:
        marks = ",".join("?" for _ in exact)
        cursor = db.execute(f"SELECT * FROM {table} WHERE ref IN ({marks}) ORDER BY ref LIMIT ?", (*sorted(exact), limit))
    else:
        tokens = [t for t in re.findall(r"[a-z0-9]+", question.lower()) if len(t) > 2 and t not in {"what","can","the","for","how","and","does","where","who"}][:16]
        if not tokens:
            return []
        query = " AND ".join(f'"{t}"' for t in tokens)
        cursor = db.execute(f"SELECT * FROM {table} WHERE {table} MATCH ? ORDER BY bm25({table}, 4, 2, 1, 0), ref LIMIT ?", (query, limit))
    return [dict(row) for row in cursor]

def answer(db, question, role):
    evidence = retrieve(db, question, role)
    return {"status": "evidence" if evidence else "abstain", "mode": "extractive", "evidence": evidence}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--role", choices=ROLES, default="public", help="Synthetic role simulation, not authentication.")
    args = parser.parse_args()
    print(json.dumps(answer(index(), args.question, args.role), indent=2))
