import { api } from "./api.js";

const $ = id => document.getElementById(id);
const money = n => n == null ? "Unavailable" : "$" + (Math.ceil(n * 100) / 100).toFixed(2);
const pct = n => (100 * n).toFixed(1) + "%";
const points = n => (n > 0 ? "+" : "") + (100 * n).toFixed(1);
const breakdown = labels => Object.entries(labels || {}).map(([name, g]) =>
  name + " " + g.before + " to " + g.after + " of " + g.n).join(", ");
const terminal = new Set(["FAILED", "ERROR", "CANCELED", "CANCELLED", "DELETED", "TIMEOUT"]);

export async function quick() {
  const root = $("view-root");
  root.classList.add("quick");
  root.innerHTML = `
    <div class="eyebrow">Quick training</div>
    <h1>Fine-tune a model</h1>
    <p>Get a private adapter in your Hugging Face account and a before-and-after score on held-out examples.</p>
    <section class="q-card">
      <form id="q-auth">
        <label for="q-token">Hugging Face token</label>
        <div class="q-line">
          <input type="password" id="q-token" placeholder="hf_…" required autocomplete="off" spellcheck="false">
          <button id="q-connect" class="secondary-btn">Connect</button>
        </div>
        <small>Kept in server memory. <a id="q-create" target="_blank" rel="noreferrer">Create a token</a></small>
      </form>
      <div id="q-account" class="q-line" hidden><strong id="q-user"></strong>
        <button class="ghost-btn" id="q-switch">Change token</button></div>
      <div role="alert" id="q-auth-error"></div>
      <fieldset id="q-fields">
        <label for="q-model">Model</label><select id="q-model"></select>
        <label for="q-job">Training job</label><select id="q-job"></select>
        <p id="q-description"></p>
        <details id="q-example"><summary>Example input and expected output</summary><pre class="q-example" id="q-pair"></pre></details>
        <details id="q-data"><summary>Use your own data</summary>
          <p>JSONL or CSV with id, split (train or eval), prompt and target. Keep evaluation examples separate. Use the same answer format as this task.</p>
          <input type="file" id="q-upload" accept=".jsonl,.csv">
          <button class="ghost-btn" id="q-reset">Use sample data</button>
        </details>
        <details id="q-pilot" hidden><summary id="q-pilot-title">Recorded CPU pilot</summary><p id="q-observed"></p></details>
        <div id="q-review" aria-live="polite"></div>
        <div id="q-budget-row" hidden><label for="q-budget">Admission budget (USD)</label>
          <input id="q-budget" type="number" min="0.01" step="0.01"></div>
        <button id="q-start" class="primary-btn" disabled>Checking plan…</button>
        <div id="q-external" hidden>
          <p>Use an external multimodal trainer for Inkling. This app can prepare the files and score your predictions. No HF job is submitted.</p>
          <a class="secondary-btn" id="q-pack">Download training pack</a>
          <label for="q-predictions">Score completed predictions.json</label>
          <input type="file" id="q-predictions" accept=".json">
        </div>
      </fieldset>
      <section id="q-progress" aria-live="polite" hidden></section>
      <div role="alert" id="q-error"></div>
    </section>
    <div id="q-results" hidden></div>
    <p class="q-links"><a id="q-card-link" target="_blank" rel="noreferrer">Model card</a>
    <span> · </span><a href="?mode=studio">Full studio &amp; run history</a></p>`;

  let auth, models, model, job, payload, plan, version = 0, seed = 42, budget, active;
  const fields = $("q-fields"), start = $("q-start"), review = $("q-review");
  const error = $("q-error"), progress = $("q-progress"), results = $("q-results");
  function account() {
    $("q-auth").hidden = auth.authenticated;
    $("q-account").hidden = !auth.authenticated;
    $("q-user").textContent = "Connected · @" + auth.username;
    $("q-create").href = auth.prefilled_token_url || "https://huggingface.co/settings/tokens";
  }
  function status(message) {
    progress.hidden = false;
    progress.textContent = message;
  }
  function button(parent, title, action) {
    const btn = document.createElement("button");
    btn.className = "secondary-btn";
    btn.textContent = title;
    btn.onclick = action;
    parent.append(btn);
  }
  function selectModel(initialJob) {
    model = models.find(m => m.id === $("q-model").value);
    $("q-card-link").href = "https://huggingface.co/" + model.repo;
    $("q-job").replaceChildren(...model.jobs.map(j => new Option(
      j.name + (model.external ? "" : " · ~" + money(j.estimate)), j.id)));
    if (model.id === "qwen-small" && model.jobs.some(j => j.id === "qwen-small-intent")) $("q-job").value = "qwen-small-intent";
    const matched = model.jobs.find(j => j.id === initialJob) ||
      model.jobs.find(j => j.recipe && j.recipe === job?.recipe);
    if (matched) $("q-job").value = matched.id;
    return selectJob();
  }
  function selectJob() {
    job = model.jobs.find(j => j.id === $("q-job").value);
    const studio = "?" + new URLSearchParams({mode: "studio", model: model.id, job: job.id});
    $("mode-link").href = document.querySelector(".q-links a:last-child").href = studio;
    $("q-description").textContent = job.summary + " " + (model.gated ? "Requires accepting the model terms." : "");
    $("q-example").hidden = !job.example;
    $("q-pilot").hidden = true;
    $("q-pair").textContent = job.example ? job.example.prompt + "\n\n" + job.example.target : "";
    $("q-upload").value = $("q-predictions").value = "";
    $("q-data").open = false;
    budget = undefined;
    seed = 42;
    return preview();
  }
  async function preview() {
    const serial = ++version;
    error.textContent = "";
    start.hidden = $("q-data").hidden = model.external;
    $("q-external").hidden = !model.external;
    $("q-budget-row").hidden = true;
    results.hidden = true;
    plan = null;
    start.disabled = true;
    if (model.external) {
      review.textContent = "";
      $("q-pack").href = "/api/v1/guided/" + model.id + "/" + job.id + "/pack";
      return;
    }
    start.textContent = "Checking plan…";
    review.textContent = "";
    try {
      const file = $("q-upload").files[0];
      $("q-pilot").hidden = true;
      const request = {model_id:model.id, preset_id:job.id, seed, budget_usd:budget};
      if (file) {
        if (file.size > 5 * 1024 * 1024) throw Error("Use the CLI for files over 5 MiB.");
        request.custom_content = await file.text();
        if (!request.custom_content.trim()) throw Error("This file is empty.");
        request.custom_filename = file.name;
      }
      const next = await api.planJob(request);
      if (serial !== version) return;
      plan = next;
      payload = request;
      const q = plan.quote;
      review.innerHTML = `<div class="q-stats">
        <div><small>${q.live ? "Live" : "Offline"} estimate</small><strong>${money(q.estimated_max_usd)}</strong></div>
        <div><small>Time limit</small><strong>${plan.minutes} min</strong></div>
        <div><small>Train / test</small><strong>${plan.train_rows} / ${plan.eval_rows}</strong></div>
      </div>`;
      $("q-pilot").hidden = !job.pilot || !!file || job.pilot.data_sha256 !== plan.data_sha256 ||
        job.pilot.model !== plan.model_repo || (plan.manifest.revision && job.pilot.revision !== plan.manifest.revision);
      if (!$("q-pilot").hidden) {
        $("q-pilot-title").textContent = "Recorded CPU pilot · " +
          job.pilot.runs.map(t => Math.round(t.candidate * t.n) + "/" + t.n).join(" and ") + " correct";
        $("q-observed").textContent = "Two runs on 32 synthetic test rows. Exact action codes, six generated tokens. " +
          job.pilot.runs.map(t => "Seed " + t.seed + " · " + pct(t.baseline) + " to " + pct(t.candidate) + ". " + breakdown(t.labels)).join(". ") +
          ". Same test set across seeds. Results may differ on new phrasing, devices or model revisions.";
      }
      const note = document.createElement("small");
      note.textContent = (file ? file.name : "Synthetic data") + " · " + plan.flavor + " · LoRA · Seed " + seed +
        ". Answers up to " + plan.manifest.settings.limit + " tokens. Compute at full timeout. Actual runtime and bill may differ. Menu prices use offline rates.";
      review.append(note);
      if (!q.within_budget || budget !== undefined) {
        $("q-budget-row").hidden = false;
        $("q-budget").value = plan.budget_usd;
      }
      const blocked = !auth.authenticated ? "Connect a token to train" : !q.live ? "Live pricing unavailable" :
        !q.within_budget ? "Over budget · adjust above" : "";
      start.disabled = Boolean(blocked);
      start.textContent = blocked || "Review paid run →";
      start.onclick = () => {
        if (!plan || plan !== next) return;
        note.textContent = "Submit a paid HF job as @" + auth.username + " on " + plan.flavor +
          " for up to " + plan.minutes + " min. Estimated compute " + money(q.estimated_max_usd) +
          ". Private dataset and adapter repositories. Admission budget " + money(plan.budget_usd) +
          " is not a billing cap. Data: " + (file ? file.name : "synthetic sample") + ". Seed " + seed + ".";
        start.textContent = "Confirm & train · " + money(q.estimated_max_usd);
        start.onclick = () => launch(next);
      };
    } catch (e) {
      if (serial !== version) return;
      error.textContent = e.message;
      start.textContent = "Plan unavailable";
    }
  }
  async function launch(approved) {
    if (approved !== plan || active || fields.disabled) return;
    fields.disabled = true;
    $("q-switch").disabled = true;
    status("Submitting your approved job…");
    try {
      const run = await api.runJob({...payload, paid:true, plan_id:approved.plan_id, idempotency_key:approved.plan_id});
      localStorage.setItem("mt-quick-run", run.run_id);
      watch(run.run_id);
    } catch (e) {
      fields.disabled = $("q-switch").disabled = false;
      progress.hidden = true;
      await preview();
      error.textContent = e.message + " Check run history before retrying.";
    }
  }
  function finish() {
    localStorage.removeItem("mt-quick-run");
    active = null;
    fields.disabled = $("q-switch").disabled = false;
    fields.hidden = false;
    progress.hidden = true;
  }
  async function watch(id) {
    active = id;
    fields.hidden = true;
    $("q-switch").disabled = true;
    error.textContent = "";
    status("Checking " + id + "…");
    try {
      const run = await api.getJob(id);
      if (run.config?.manifest?.owner && run.config.manifest.owner !== auth.username) {
        throw Error("Reconnect the account that owns this run.");
      }
      const stage = run.stage.toUpperCase();
      if (terminal.has(stage)) {
        finish();
        await selectModel();
        error.textContent = id + " ended with status " + stage + ". Inspect logs in Full studio.";
        return;
      }
      if (stage === "COMPLETED") {
        status("Checking adapter files and scoring the held-out rows…");
        await api.exportJob(id);
        const report = await api.evidence(id);
        finish();
        fields.hidden = true;
        display(report);
        return;
      }
      status(stage + " · " + run.model_repo + " · " + id + ". You can leave and return while the job runs.");
      button(progress, "Cancel job", async () => {
        if (!confirm("Cancel this paid training run?")) return;
        try { await api.cancelJob(id); if (active === id) status("Cancellation requested. Waiting for provider status…"); } catch (e) { error.textContent = e.message; }
      });
      setTimeout(() => { if (active === id) watch(id); }, 15000);
    } catch (e) {
      status("Unable to refresh " + id + ". No new job has been submitted.");
      button(progress, "Stop tracking locally", () => {finish(); location.reload();});
      error.textContent = e.message;
      button(progress, "Retry refresh", () => watch(id));
      $("q-switch").disabled = false;
    }
  }
  function display(r) {
    results.hidden = false;
    const [lo, hi] = r.interval;
    const verdict = r.n < 30 ? "Small sample · inconclusive" : lo > 0 ? "Improved on this test set" :
      hi < 0 ? "Regressed on this test set" : "No clear difference";
    results.innerHTML = `<div class="eyebrow">Held-out results</div><h2>${verdict}</h2>
      <div class="q-stats"><div><small>Before</small><strong>${pct(r.baseline)}</strong></div>
      <div><small>After</small><strong>${pct(r.candidate)}</strong></div>
      <div><small>Change</small><strong>${points(r.gain)} pp</strong></div></div>`;
    const text = document.createElement("p");
    text.textContent = r.model + " · " + r.metric + " · " + r.n + " rows. " + r.better + " improved, " +
      r.tied + " tied, " + r.worse + " regressed. Paired 95% bootstrap interval " + points(lo) +
      " to " + points(hi) + " percentage points. Related examples can narrow this interval. " +
      (r.run_id ? "Verified export · " + r.run_id : "User-supplied predictions") +
      ". Validate on independent data and repeat with other seeds before drawing wider conclusions.";
    results.append(text);
    if (breakdown(r.labels)) {
      const detail = document.createElement("p");
      detail.textContent = "Correct by label · " + breakdown(r.labels);
      results.append(detail);
    }
    if (r.manifest) {
      const destinations = document.createElement("p");
      destinations.className = "q-line";
      for (const [label, url] of [["Open Hub adapter", r.adapter_url], ["Open Hub dataset", r.dataset_url]]) {
        const link = document.createElement("a");
        link.href = url;
        link.textContent = label;
        link.target = "_blank";
        link.rel = "noreferrer";
        destinations.append(link);
      }
      results.append(destinations);
      const files = document.createElement("small");
      files.textContent = "Local files · runs/" + r.run_id + "/adapter/ · Load the adapter with " +
        r.model + " at revision " + r.manifest.revision.slice(0, 12) + ".";
      results.append(files);
      const repeats = document.createElement("p");
      const trials = [{seed:r.manifest.settings.seed, gain:r.gain}, ...r.related_runs];
      const seeds = new Set(trials.map(t => t.seed));
      repeats.textContent = seeds.size === 1 ? "One seed tested. Repeat to check consistency." :
        "Matched runs on this machine · " + trials.map(t => "seed " + t.seed + " " + points(t.gain) + " pp").join(" · ");
      results.append(repeats);
    }
    button(results, "Save evidence", () => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(r,null,2)], {type:"application/json"}));
      a.download = (r.run_id || "external") + "-evidence.json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    });
    if (r.run_id && payload && plan?.plan_id === r.plan_id) {
      button(results, "Review another seed", () => {seed++; while (r.related_runs.some(t => t.seed === seed)) seed++; fields.hidden = false; preview();});
    }
    button(results, "New experiment", () => location.reload());
  }
  $("q-switch").onclick = () => {
    $("q-account").hidden = true;
    $("q-auth").hidden = false;
    $("q-token").focus();
    fields.disabled = true;
    start.disabled = true;
    plan = null;
    version++;
  };
  $("q-auth").onsubmit = async e => {
    e.preventDefault();
    $("q-connect").disabled = true;
    $("q-auth-error").textContent = "";
    try {
      auth = await api.setToken($("q-token").value.trim(), "memory", true, true);
      account();
      fields.disabled = false;
      if (active) watch(active);
      else if (fields.hidden) location.reload();
      else await preview();
    } catch {
      $("q-auth-error").textContent = "Connection failed. Check token permissions and try again.";
    } finally {
      $("q-token").value = "";
      $("q-connect").disabled = false;
    }
  };
  $("q-predictions").onchange = async () => {
    const file = $("q-predictions").files[0];
    const serial = ++version;
    if (!file) return;
    results.hidden = true;
    error.textContent = "";
    try {
      if (file.size > 5 * 1024 * 1024) throw Error();
      const report = await api.scoreExternal(model.id, job.id, JSON.parse(await file.text()));
      if (serial === version) display(report);
    } catch { error.textContent = "Check predictions.json. Fill both groups for every held-out ID."; }
  };
  $("q-model").onchange = () => selectModel();
  $("q-job").onchange = selectJob;
  $("q-upload").onchange = preview;
  $("q-reset").onclick = () => { $("q-upload").value = ""; preview(); };
  $("q-budget").onchange = () => {budget = Number($("q-budget").value); preview();};
  fields.disabled = true;
  $("q-connect").disabled = true;
  try {
    [auth, models] = await Promise.all([api.authStatus(true), api.guided()]);
    account();
    $("q-model").replaceChildren(...models.map(m => new Option(m.repo + (m.external ? " · External" : ""), m.id)));
    const params = new URLSearchParams(location.search);
    const initialModel = params.get("model") || "qwen-small";
    if (models.some(m => m.id === initialModel)) $("q-model").value = initialModel;
    fields.disabled = $("q-connect").disabled = false;
    const id = localStorage.getItem("mt-quick-run");
    if (id) {
      model = models.find(m => m.id === $("q-model").value);
      job = model.jobs[0];
      if (auth.authenticated) watch(id);
      else { active = id; fields.hidden = true; status("Reconnect to resume tracking " + id); }
    } else {
      // Support task-first deep links: ?mode=quick&task=lecture-advisor&model=mistral
      const taskKey = params.get("task");
      let jobKey = params.get("job");
      if (taskKey && !jobKey) {
        const candidate = models.flatMap(m => m.jobs).find(j => j.recipe === taskKey);
        if (candidate) jobKey = candidate.id;
      }
      await selectModel(jobKey);
    }
  } catch (e) { error.textContent = e.message; }
}
