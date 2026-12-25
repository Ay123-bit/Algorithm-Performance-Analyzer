"use strict";
const $ = id => document.getElementById(id);
const names = {bubble:"Bubble sort", selection:"Selection sort", insertion:"Insertion sort", merge:"Merge sort", quick:"Quick sort", linear:"Linear search", binary:"Binary search"};
let latest = null;
const number = n => new Intl.NumberFormat().format(n);
function duration(ns) {
  if (ns >= 1e9) return `${(ns / 1e9).toFixed(2)} s`;
  if (ns >= 1e6) return `${(ns / 1e6).toFixed(2)} ms`;
  if (ns >= 1e3) return `${(ns / 1e3).toFixed(2)} µs`;
  return `${number(ns)} ns`;
}
function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function renderChart() {
  if (!latest) return;
  const metric = $("metric").value;
  const max = Math.max(1, ...latest.results.map(r => r[metric]));
  $("chart").replaceChildren();
  for (const r of latest.results) {
    const row = element("div", undefined, "bar-row");
    const track = element("div", undefined, "bar-track");
    const fill = element("div", undefined, "bar-fill");
    fill.style.width = `${r[metric] / max * 100}%`;
    track.append(fill);
    row.append(element("span", names[r.algorithm]), track,
      element("span", metric === "elapsed_ns" ? duration(r[metric]) : number(r[metric]), "bar-value"));
    $("chart").append(row);
  }
}
function renderPreview() {
  if (!latest) return;
  const selected = $("preview-select").value;
  const values = selected === "input" ? latest.preview : latest.results.find(r => r.algorithm === selected).preview;
  $("preview").replaceChildren(...values.map(v => element("span", String(v), "chip")));
}
function render() {
  $("stat-size").textContent = number(latest.size);
  $("stat-count").textContent = latest.results.length;
  const fastest = latest.results.reduce((a,b) => a.elapsed_ns <= b.elapsed_ns ? a : b);
  $("stat-fast").textContent = duration(fastest.elapsed_ns);
  $("stat-name").textContent = names[fastest.algorithm];
  $("rows").replaceChildren();
  $("preview-select").replaceChildren(new Option("Input data", "input"));
  for (const r of latest.results) {
    const tr = element("tr");
    const search = r.algorithm === "linear" || r.algorithm === "binary";
    for (const value of [names[r.algorithm], duration(r.elapsed_ns), number(r.comparisons), number(r.swaps), number(r.writes), search ? (r.found_index < 0 ? "Not found" : r.found_index) : "—"]) tr.append(element("td", String(value)));
    $("rows").append(tr);
    if (!search) $("preview-select").add(new Option(names[r.algorithm], r.algorithm));
  }
  renderChart(); renderPreview(); $("export").disabled = false;
}
function makePayload() {
  const algorithms = Array.from(document.querySelectorAll('input[name="algo"]:checked'), n => n.value);
  if (!algorithms.length) throw new Error("Select at least one algorithm.");
  const payload = {algorithms, runs:Number($("runs").value), key:Number($("key").value)};
  if ($("pattern").value === "manual") {
    const raw = $("values").value.trim();
    if (!raw) throw new Error("Enter at least one integer.");
    const parts = raw.split(/[\s,]+/);
    if (parts.some(x => !/^-?\d+$/.test(x))) throw new Error("Custom values must be integers separated by commas or spaces.");
    payload.values = parts.map(Number);
  } else Object.assign(payload, {pattern:$("pattern").value, size:Number($("size").value), seed:Number($("seed").value)});
  return payload;
}
async function runBenchmark(event) {
  if (event) event.preventDefault();
  $("error").hidden = true;
  try {
    const payload = makePayload();
    $("run").disabled = true; $("run").textContent = "Running…";
    const response = await fetch("/api/analyze", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Benchmark failed.");
    latest = data; render();
  } catch (error) {
    $("error").textContent = error.message; $("error").hidden = false;
  } finally { $("run").disabled = false; $("run").textContent = "▶ Run benchmark"; }
}
$("pattern").addEventListener("change", () => {
  const manual = $("pattern").value === "manual";
  $("generated").hidden = manual; $("custom").hidden = !manual;
  $("size").disabled = manual; $("seed").disabled = manual;
});
$("config").addEventListener("submit", runBenchmark);
$("metric").addEventListener("change", renderChart);
$("preview-select").addEventListener("change", renderPreview);
$("export").addEventListener("click", () => {
  if (!latest) return;
  const lines = [["algorithm","dataset_size","runs","search_key","elapsed_ns","comparisons","swaps","writes","found_index"]];
  for (const r of latest.results) lines.push([r.algorithm, latest.size, latest.runs, latest.key, r.elapsed_ns, r.comparisons, r.swaps, r.writes, r.found_index]);
  const blob = new Blob([lines.map(row => row.join(",")).join("\n") + "\n"], {type:"text/csv;charset=utf-8"});
  const url = URL.createObjectURL(blob), a = element("a");
  a.href = url; a.download = "algorithm-results.csv"; a.click(); URL.revokeObjectURL(url);
});
runBenchmark();
