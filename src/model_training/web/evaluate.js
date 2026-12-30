// Evaluation-only experience for frontier/external models (Ergo, Inkling).
// No paid training controls. Download a pack, run externally, import predictions.
import { api } from "./api.js";

const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"]/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

export async function evaluate() {
  const root = $("view-root");
  root.classList.remove("quick", "stanford-view");
  root.innerHTML = `
    <div class="eyebrow">Evaluation only</div>
    <h1>Compare a frontier model</h1>
    <p>Download a task pack, run the external model, then import predictions. No training job is submitted and no local weights are downloaded.</p>
    <section class="q-card">
      <label for="ev-task">Task</label>
      <select id="ev-task"></select>
      <label for="ev-model">Model</label>
      <select id="ev-model"></select>
      <p id="ev-description"></p>
      <div id="ev-badges"></div>
      <p><a class="secondary-btn" id="ev-pack" target="_blank" rel="noreferrer">Download evaluation pack</a></p>
      <label for="ev-predictions">Import predictions.json</label>
      <input type="file" id="ev-predictions" accept=".json">
      <div id="ev-result" aria-live="polite"></div>
      <p id="ev-note">Supplied predictions are unverified unless generated through a reproducible, digest-pinned evaluation job.</p>
    </section>`;

  let catalog;
  try {
    catalog = await api.finetuneCatalog();
  } catch (err) {
    $("ev-result").textContent = err.message;
    return;
  }
  const tasks = catalog.tasks.filter(t =>
    t.offers.some(o => o.capability === "evaluate"));
  $("ev-task").replaceChildren(...tasks.map(t => new Option(t.title, t.key)));
  const params = new URLSearchParams(location.search);
  const wantedTask = params.get("task");
  const wantedModel = params.get("model");
  if (wantedTask && tasks.some(t => t.key === wantedTask)) {
    $("ev-task").value = wantedTask;
  }

  function selectTask() {
    const task = tasks.find(t => t.key === $("ev-task").value);
    const models = task.offers.filter(o => o.capability === "evaluate");
    $("ev-model").replaceChildren(...models.map(o => new Option(`${o.model} · ${o.lab}`, o.model)));
    if (wantedModel && models.some(o => o.model === wantedModel)) {
      $("ev-model").value = wantedModel;
    }
    selectModel();
  }

  function selectModel() {
    const task = tasks.find(t => t.key === $("ev-task").value);
    const offer = task.offers.find(o => o.model === $("ev-model").value && o.capability === "evaluate");
    $("ev-description").textContent = offer?.reason || "";
    $("ev-badges").innerHTML = `<span class="badge warn">Evaluate only</span> <span class="badge">${esc(task.license || "See model card")}</span>`;
    $("ev-pack").href = `/api/v1/finetune/evaluate/${encodeURIComponent(task.key)}/${encodeURIComponent($("ev-model").value)}`;
    $("ev-pack").onclick = async event => {
      event.preventDefault();
      try {
        const info = await api.finetuneEvaluate(task.key, $("ev-model").value);
        const response = await fetch(info.pack);
        if (!response.ok) throw new Error("Pack unavailable");
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${task.key}-${info.model}.zip`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 2000);
      } catch (err) {
        $("ev-result").textContent = err.message;
      }
    };
  }

  $("ev-task").onchange = selectTask;
  $("ev-model").onchange = selectModel;
  $("ev-predictions").onchange = async () => {
    const file = $("ev-predictions").files[0];
    if (!file) return;
    try {
      const payload = JSON.parse(await file.text());
      const task = tasks.find(t => t.key === $("ev-task").value);
      const result = await api.scoreExternal($("ev-model").value, task.recipe, payload);
      $("ev-result").innerHTML = `<pre>${esc(JSON.stringify(result, null, 2))}</pre>`;
    } catch (err) {
      $("ev-result").textContent = err.message;
    }
  };
  selectTask();
}