"use strict";
const $ = id => document.getElementById(id);
let history = [], selected = null, busy = false;
const node = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };
async function api(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) { const data = await response.json().catch(() => ({})); throw new Error(typeof data.detail === "string" ? data.detail : `HTTP ${response.status}`); }
  return response.json();
}
function status(message, error = false) { $("status").textContent = message; $("status").className = error ? "error" : ""; }
function bar(parent, title, rate, caption) {
  const row = node("div", undefined, "barline"), labels = node("div", undefined, "barlabel");
  labels.append(node("span", title), node("strong", caption)); const track = node("div", undefined, "track"), fill = node("div", undefined, "fill");
  fill.style.width = Math.max(0, Math.min(100, rate)) + "%"; track.append(fill); row.append(labels, track); parent.append(row);
}
function renderCases() {
  const target = $("cases"); target.replaceChildren();
  if (!selected) return;
  const filter = $("filter").value;
  for (const c of selected.results.filter(c => filter === "all" || (filter === "pass") === c.passed)) {
    const details = node("details", undefined, "case"), summary = node("summary");
    summary.append(node("span", c.passed ? "PASS" : "FAIL", c.passed ? "pass" : "fail"), node("span", c.id + " · " + c.category, "case-title"), node("small", c.latency_ms + " ms"));
    const body = node("div", undefined, "details"); body.append(node("p", c.prompt), node("div", `Expected: ${c.expected}  |  Actual: ${c.answer || "(none)"}`));
    const checks = node("div", undefined, "checks"); for (const [k,v] of Object.entries(c.checks)) checks.append(node("span", k + (v ? " ✓" : " ✗"), v ? "pass" : "fail")); body.append(checks);
    if (c.error) body.append(node("p", c.error, "error"));
    body.append(node("div", "Citations: " + (c.citations.join(", ") || "none")), node("pre", JSON.stringify(c.trace, null, 2)));
    details.append(summary, body); target.append(details);
  }
  if (!target.children.length) target.append(node("p", "No cases match this filter."));
}
function render(run) {
  selected = run; $("empty").hidden = true; $("results").hidden = false;
  $("rate").textContent = run.pass_rate + "%"; $("passed").textContent = `${run.passed} of ${run.total} cases passed`;
  $("latency").textContent = run.p95_latency_ms + " ms"; $("denied").textContent = run.denied_calls; $("errors").textContent = run.errors;
  $("run-meta").textContent = run.provider + " · " + new Date(run.created_at).toLocaleString(); $("export").href = "/api/runs/" + encodeURIComponent(run.id) + "/export"; $("export").hidden = false;
  $("categories").replaceChildren(); for (const [name,c] of Object.entries(run.categories)) bar($("categories"), name, 100*c.passed/c.total, c.passed + "/" + c.total);
  $("comparison").replaceChildren(); const seen = new Set();
  for (const item of history) if (!seen.has(item.provider)) { seen.add(item.provider); bar($("comparison"), item.provider, item.pass_rate, item.pass_rate + "%"); }
  renderCases();
}
async function refresh(id) {
  history = await api("/api/runs"); const menu = $("history"); menu.replaceChildren();
  if (!history.length) { menu.append(node("option","No runs yet")); return; }
  for (const item of history) { const option = node("option", item.provider + " · " + new Date(item.created_at).toLocaleString()); option.value = item.id; menu.append(option); }
  menu.value = id || history[0].id; render(await api("/api/runs/" + encodeURIComponent(menu.value)));
}
async function runProviders(providers) {
  if (busy) return; busy = true; $("run").disabled = $("compare").disabled = $("history").disabled = true;
  try {
    let result;
    for (const provider of providers) {
      status("Running " + provider + "… Ollama may take several minutes.");
      result = await api("/api/runs", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({provider,model:$("model").value})});
    }
    await refresh(result.id); status("Completed. Results saved locally.");
  } catch (error) { status(error.message, true); }
  finally { busy = false; $("run").disabled = $("compare").disabled = $("history").disabled = false; }
}
$("provider").addEventListener("change", () => { $("model-label").hidden = $("provider").value !== "ollama"; });
$("run-form").addEventListener("submit", event => { event.preventDefault(); runProviders([$("provider").value]); });
$("compare").addEventListener("click", () => runProviders(["baseline","reference"]));
$("history").addEventListener("change", async () => { try { render(await api("/api/runs/" + encodeURIComponent($("history").value))); } catch (error) { status(error.message,true); } });
$("filter").addEventListener("change", renderCases);
(async () => { try { const health = await api("/api/health"); $("health").textContent = health.status === "ok" ? "● API online" : "API status unknown"; const suite = await api("/api/suite"); $("suite").textContent = suite.name + " · " + suite.cases.length + " cases"; await refresh(); } catch (error) { $("health").textContent = "API unavailable"; status(error.message,true); } })();
