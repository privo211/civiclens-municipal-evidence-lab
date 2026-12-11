"use strict";
const form = document.querySelector("#ask");
const question = document.querySelector("#question");
const result = document.querySelector("#result");
const trace = document.querySelector("#trace");
const submit = document.querySelector("#submit");
const add = (tag, label, parent = result) => {
  const element = document.createElement(tag);
  element.textContent = label;
  parent.append(element);
  return element;
};
async function run() {
  if (submit.disabled || !question.value.trim()) return;
  submit.disabled = true;
  result.replaceChildren();
  add("p", "Checking the reviewed fixtures…");
  trace.textContent = "Running…";
  try {
    const response = await fetch("/api/ask", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({question: question.value})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error ?? "Request failed.");
    result.replaceChildren();
    add("strong", data.status === "evidence" ? "Supported by example evidence" : "Insufficient evidence");
    add("p", data.answer ?? data.reason);
    if (data.citations?.length) {
      const citations = add("ol", "");
      for (const source of data.citations) {
        add("li", [source.ref, source.field ?? source.locator, source.source_url ?? source.url,
          source.snapshot_sha256 ? "SHA-256 " + source.snapshot_sha256.slice(0, 12) : ""]
          .filter(Boolean).join(" · "), citations);
      }
    }
    trace.textContent = JSON.stringify({decision_steps: data.steps, search: data.retrieval ?? null,
      mode: data.mode ?? null, elapsed_ms: data.elapsed_ms}, null, 2);
  } catch (err) {
    result.replaceChildren();
    add("p", err.message);
    trace.textContent = "No trace available.";
  } finally {
    submit.disabled = false;
  }
}
form.addEventListener("submit", event => { event.preventDefault(); run(); });
for (const button of document.querySelectorAll(".example")) {
  button.addEventListener("click", () => { question.value = button.dataset.q; run(); });
}

(async () => {
  const panel = document.querySelector("#benchmark");
  try {
    const response = await fetch("/api/evaluation");
    if (!response.ok) throw new Error("Report unavailable");
    const data = await response.json();
    panel.replaceChildren();
    add("p", `${data.correct}/${data.total} decisions matched the synthetic labels. ${data.correct_abstentions}/${data.abstention_cases} unsupported cases abstained.`, panel);
    const table = add("table", "", panel);
    add("caption", `Raw retrieval comparison (n=${data.retrieval_comparison_cases})`, table);
    const row = add("tr", "", add("thead", "", table));
    for (const heading of ["Mode", "Recall@5", "MRR@5", "nDCG@5"]) add("th", heading, row).scope = "col";
    const body = add("tbody", "", table);
    for (const [mode, scores] of Object.entries(data.raw_retrieval_before_reviewed_topic_lookup)) {
      const r = add("tr", "", body);
      add("th", mode, r).scope = "row";
      for (const key of ["recall_at_5", "mrr_at_5", "ndcg_at_5"]) add("td", scores[key].toFixed(3), r);
    }
    add("p", data.scope, panel);
  } catch {
    panel.textContent = "Saved evaluation unavailable.";
  }
})();
