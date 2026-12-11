# Earlier retrieval experiments

These notes preserve the original development experiments. The current release entry points and results are described in the main README.

This early baseline searches five fictional records using exact reference matching and SQLite full-text ranking. It emits evidence and hashes or abstains. Private AI-assisted portfolio work, not professional or municipal software. Contents are synthetic and are not real permit or fee guidance.

Run `python3 -m unittest -v` or `python3 search.py "deck drawings"` on Python with SQLite FTS5. Run `python3 search.py INT-901` to observe default public abstention.

The role flag simulates a trusted role; it is not authentication or a deployed authorization layer. Separate per-audience indexes prevent fictional restricted documents from changing public results. This first path is extractive; the optional local semantic comparison and reviewed snapshot importer are below. There are no production permission checks or held-out benchmarks.

## Baseline evaluation

`python3 evaluate.py` reports recall, reciprocal rank, nDCG, abstention and local query timing over 16 hand-labeled synthetic development questions. See `baseline.json` for a recorded run, with case-level misses retained as regression cases. These labels share the development corpus and are not a held-out or real-world benchmark. A miss on paraphrased questions is the specific reason to test a real embedding model next.

## Optional verified semantic comparison

This runs MiniLM locally on CPU with ONNX Runtime; no question or document leaves the process. It compares SQLite keyword retrieval, cosine over normalized mean-pooled embeddings, and reciprocal rank fusion. Exact IDs take the same exact-match path in all modes; this keeps explicit references precise and prevents silent guesses. The 0.42 cosine floor is an uncalibrated development threshold.

Install locally with `python3 -m pip install --target .runtime onnxruntime==1.32.0 tokenizers==0.23.3`, then place `tokenizer.json` and the pinned `onnx/model_quint8_avx2.onnx` (as `model.onnx`) from the [original model repository](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) in `.models/`. The chosen quantized export targets compatible x86 CPUs; other machines should select and independently verify an appropriate export. Run `PYTHONPATH=.runtime python3 compare.py`. Recorded results and model hash are in `comparison.json`.

This remains a private prototype. There is no free-form answer renderer, real public-record corpus, held-out evaluation, real identity management, or publication clearance.

## Reviewed snapshot import

`python3 ingest.py fixtures/manifest.json "BLD-101"` loads local Markdown/text snapshots from a manifest with an explicit audience, source URL, reuse decision and pinned SHA-256 hash. The output cites the snapshot URL and raw hash. A modified snapshot is rejected; do not change the hash until the updated content is reviewed. Public lookups of restricted fixture IDs abstain. The current import examples are fictional, and the manifest is a trusted reviewer input, not signed proof of authorship or an automated licence check. The importer powers both the extractive and local hybrid paths. After local-model setup, run `PYTHONPATH=.runtime python semantic.py fixtures/manifest.json 'what paperwork should I submit to build a deck?'` to retrieve a cited source from a paraphrase. Run `PYTHONPATH=.runtime python -m unittest -v` for the optional real-model integration tests. It does not download sources, ingest PDF files or crawl a site.

## Optional constrained local answer selection

The Qwen model sees only passages retrieved for the selected fixture audience. It emits a passage index or an abstention, not user-facing prose. The CLI constrains that output with a grammar and the wrapper validates it. Displayed text is copied from the reviewed snapshot with its citation. This validates provenance, **not whether the cited sentence actually answers the question**.

For the optional local path, set up MiniLM as above, save the [pinned official Qwen 0.5B Q4_K_M export](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) as `.models/qwen.gguf`, and unpack the [upstream llama.cpp CPU build](https://github.com/ggml-org/llama.cpp/releases/tag/b13146) into `.runtime/llama/`. The Linux x86_64 archive used here hashes to `804a500dba2cd0096970128fa826a8ba9b60c614ec190407d6ca520183aa9dda`; the model hash is verified by the wrapper. Run `PYTHONPATH=.runtime python grounded.py fixtures/manifest.json 'What paperwork should I submit to build a deck?'`.

`PYTHONPATH=.runtime python evaluate_grounded.py` records answer and abstention behavior. The small model can choose a real but irrelevant passage when a question mentions the right document and asks for information the document does not supply. The development regression retains that failure. Do not use this prototype to make real permitting decisions.

Fee questions that match the small supported vocabulary route before semantic lookup. This fixture path requires a single year and recognized service, selects only active exact rows, separates a minimum refund fee from a refund amount, and abstains on unresolved source conflicts or a property-specific quote. The fictional values and sources are deliberate. The development record before routing is `grounded-before-fee-routing.json`, and the rerun is `grounded-development.json`. This narrow rule fixes the tested fee case; it does not validate general answer relevance.

A separate first pass on eight additional synthetic document/question cases scored 5/8 without tuning on those cases. One missed relevant bulky-waste evidence at retrieval; two picked real passages for timing questions that their sources did not answer. The fixture role checks behaved as expected. See `grounded-extra-fixtures.json`. The exact fee route does not fix those general relevance failures.

The project rejects recognized timing questions until durations and calendars have reviewed structured fields. On the same eight example cases, both timing errors became abstentions and the rerun reached 7/8; see `grounded-extra-fixtures-after-scope.json`. This is a rerun on development cases after a targeted change, not a held-out result. The bulky-waste paraphrase retrieval miss remains, and the language rules do not detect every way to ask for timing.
