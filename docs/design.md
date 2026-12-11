# Design and review notes

## Five-minute walkthrough

1. Ask for the documents needed for a deck beside a road fence. Both topic-specific documents should be cited.
2. Ask the height limit for the same fence. The engine should abstain rather than citing a sightline-review procedure that does not answer the question.
3. Compare the fictional 2026 zoning verification fee with a request for a personal refund. The first uses exact schedule rows; the second abstains.
4. Compare public and staff offline fixture requests with `python3 civic.py 'Which queue is used for WST-091?'` and the same command with `--role staff`. The shareable web interface never accepts a role override.
5. Open the evaluation panel and explain why its scores do not estimate real-world performance.

## Threat boundaries and trade-offs

| Risk | Demonstrated guard | Remaining work |
|---|---|---|
| Out-of-audience records influence an answer | Filter before constructing each index or embedding pool, then before evidence selection | Real authentication, permission synchronization, audit retention, deployment hardening |
| A plausible quote doesn't answer the question | Match a requested reviewed field; no known subject alone can authorize an answer | Better intent coverage and independent adversarial evaluation |
| Source content tries to direct behavior | Runtime displays curated extractive lines only; instruction-like fixture lines do not become evidence; no external tools execute | Review process and broader malformed/untrusted input testing |
| Stale or inconsistent monetary records | Reject years without an active schedule row and abstain on disagreement | Model effective dates, authority, amendments and stale source monitoring |
| Document changes after review | Reject a snapshot when its pinned SHA-256 differs | Signed manifests, incremental rebuild and publication workflow |
| Demo leaks questions | Public loopback interface and coarse status/timing logs only | Retention policy and privacy review before any hosted version |

**ADR 1: SQLite instead of pgvector for this release.** It makes a clean checkout runnable without Docker, a database server, or credentials. It trades away durable vector indexing and operational realism.

**ADR 2: Evidence-first instead of unconstrained answer generation.** The optional local model experiment exposed plausible citations that did not actually answer some questions. The release prefers bounded field selection for the schema it can verify. This reduces topic coverage but lets a reviewer reproduce why an answer was given.

**ADR 3: No real municipal data in the repository.** Synthetic records let reviewers reproduce the behavior and test role boundaries without licensing or operational-data risks.

## Attribution

AI-assisted implementation assembled with Carbon. All source snippets represent invented municipalities and procedures. The project demonstrates a portfolio prototype, not professional deployment, official affiliation, or prior experience with technologies that are not implemented here.
