# CivicLens · Municipal Evidence Lab

CivicLens is a local-first retrieval and evidence demo for **fictional** municipal services. Instead of guessing when a resident asks for a fee, dimension, or deadline that isn't documented, it explains why it can't answer. When it does answer, the review interface shows the exact passage and its source hash.

Independent portfolio demo. The sample records and fees are fictional. CivicLens is not affiliated with any government or employer and does not provide official advice.

[Open the live demo](https://civiclens-demo-phi.vercel.app/) or jump to the [evidence workbench](https://civiclens-demo-phi.vercel.app/#evidence-workbench).

## What to try

1. **Ask CivicLens:** use the three example questions to see a cited passage, an exact fee lookup, or abstention when the source does not answer the question. Open the retrieval inspector to see the search and decision steps.
2. **Evidence workbench:** compare an archived form, a current conflict, a missing governing schedule, and a future version. Each scenario runs the same server-side fee policy as the question UI. See which rows the policy included, excluded, or flagged for a human reviewer. These guided scenarios are separate from the regression report.
3. **Evaluation:** compare saved keyword, vector, and hybrid retrieval scores, then read the fixture scope and limitations. The hosted question UI still returns evidence rather than generated answers.

## Run from a clean checkout

Requires Python 3.11+ with SQLite FTS5. The default CLI, interface, and core tests require no packages, API keys, or data downloads.

```bash
python3 -m unittest -v
python3 civic.py "What paperwork should I submit for a deck permit?"
python3 app.py
```

Open `http://127.0.0.1:8765`. Try deck paperwork for an extractive citation, the 2026 fictional zoning-letter fee for the structured path, or fence height for abstention. Expand **Retrieval inspector** to compare ranked candidates with the reviewed topic and field selected for the decision.

## Architecture and decisions

```text
Reviewed fixture files + SHA-256 manifest
    → separate full-text indexes and optional embedding matrices by audience
    → exact reference or keyword/vector candidates → reciprocal rank fusion
    → bounded topic/field check → exact source passage, or abstain
Amounts → separate exact service/year lookup → synthetic schedule row, or abstain
```

- **Scope first.** The local web server fixes the audience to public and rejects extra request fields. The offline CLI can simulate staff and admin audiences for testing; those flags are not authentication. Restricted records are excluded before full-text and vector retrieval.
- **Retrieve, then verify the field.** SQLite FTS5 and optional MiniLM produce candidates and a trace. A narrow reviewed topic lookup adds candidates for supported aliases; the requested field has to exist in the cited fixture. This rejects a relevant document that doesn't contain the requested information. The answer is extractive, not free-form generation. The [explicitly separate local Qwen experiment](docs/experiments.md) demonstrates passage selection and its failure modes.
- **Keep amounts structured.** Fee resolution uses one recognized service and year, a reviewed active schedule row, and exact integer cents. Conflicting rows, old figures, and applicant-specific refund questions abstain rather than falling back to retrieval.
- **Make the failure inspectable.** The UI displays only text, exposes the decision path, and logs outcome and timing without retaining questions. The release includes examples for cross-topic questions, confined audience access, a synthetic document containing instruction-like text, and falsifiable edge cases.

## Results

Saved [release evaluation](release-evaluation.json) from a local MiniLM run: **49/49 synthetic regression cases**, including **20/20 expected abstentions**. These cases informed the rules and are **not held-out, generalization, or production performance results**. A match means the expected document reference(s) or structured fee were returned; it does not constitute independent semantic scoring.

| Raw retrieval mode | Recall@5 | MRR@5 | nDCG@5 |
|---|---:|---:|---:|
| Keyword | 0.556 | 0.556 | 0.556 |
| Vector | 0.593 | 0.593 | 0.593 |
| Hybrid RRF | 0.963 | 0.963 | 0.963 |

The 27 answerable document cases in this comparison are scored before the reviewed topic lookup. Exact-ID queries use the same shortcut in all modes; these small-sample scores should not be used to choose a production architecture. The full report includes per-case decisions and observed warm latency.

```bash
python3 evaluate_release.py
# After the model setup below:
python3 evaluate_release.py --semantic
python3 app.py --semantic
```

## Optional offline semantic model

On a compatible x86-64 Linux system, install `requirements-semantic.txt` into a virtual environment. Place the tokenizer and quantized MiniLM export from the [pinned upstream revision](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) in `.models/`: `tokenizer.json` and `onnx/model_quint8_avx2.onnx` renamed to `model.onnx`. Models are not included. No question or fixture is sent to the model host at runtime. The [experiment notes](docs/experiments.md) describe the separate, optional local Qwen selection run.

## What this release intentionally leaves out

No live County corpus, crawler, live municipal answers, production identity, or formal accessibility certification. The demo uses SQLite and local arrays rather than PostgreSQL/pgvector, and has no cross-encoder, hosted model, agent tool execution, PDF importer or MCP endpoint. See the [design and review notes](docs/design.md) for threat boundaries and a short interview/demo walkthrough.

## Vercel deployment

Import this repository into a Vercel Hobby project from its root, select **Other** as the framework if prompted, and use **main** as the production branch. The checked-in configuration serves `web/` and the Python functions under `api/`. No secrets, paid integrations, or external runtime dependencies are required. The hosted configuration uses only the public synthetic manifest, not the offline staff/admin simulation or local embedding model. Its dashboard is a copy of the recorded offline evaluation.
