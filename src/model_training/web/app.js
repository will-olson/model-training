import { api } from "./api.js";

const TABS = [
  { id: "launch", label: "Launch" },
  { id: "runs", label: "Runs" },
  { id: "evaluate", label: "Evaluate" },
  { id: "data", label: "Data & Smoke" },
];

const FLAVORS = ["l4x1", "a10g-small", "a10g-large", "a100-large", "h200", "h200x2"];

const state = {
  tab: "launch",
  auth: null,
  recipes: [],
  selectedRecipe: "qwen",
  selectedPresetId: null,
  form: {
    method: "lora",
    backend: "peft",
    flavor: "l4x1",
    epochs: 2,
    minutes: 30,
    budget_usd: 5,
    through: 2,
    trackio_project: "",
    custom_content: null,
    custom_filename: null,
  },
  plan: null,
  planError: null,
  launchConfirm: false,
  launching: false,
  runs: [],
  runsLoading: false,
  report: null,
  reportFilter: "all",
  compareTarget: "",
  comparePrompt: "",
  compareResult: null,
  compareLoading: false,
  dataRecipe: "qwen",
  samples: {},
  sampleIdx: 0,
  validationResult: null,
  smokeRunning: false,
  smokeResult: null,
  activeLogRunId: null,
  logEventSource: null,
};

const $ = (sel) => document.querySelector(sel);
const esc = (s) =>
  String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");

let toastTimer = null;
function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.hidden = true;
  }, 3200);
}

// ── Theme ─────────────────────────────────────────────────────────────────

function initTheme() {
  const saved = localStorage.getItem("mt-theme") || "dark";
  document.documentElement.setAttribute("data-theme", saved);
  $("#theme-toggle").addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("mt-theme", next);
  });
}

// ── Auth Pill & Modal ─────────────────────────────────────────────────────

function renderAuthPill() {
  const pill = $("#auth-pill");
  const label = $("#auth-pill-label");
  if (!state.auth) return;
  if (state.auth.authenticated) {
    pill.classList.add("connected");
    label.textContent = `@${state.auth.username} · ${state.auth.jobs_available ? "Unlocked" : "Connected"}`;
  } else {
    pill.classList.remove("connected");
    label.textContent = "Connect HF Token";
  }
}

function openAuthModal() {
  renderAuthModal();
  $("#auth-modal").hidden = false;
}

function closeAuthModal() {
  $("#auth-modal").hidden = true;
}

function renderAuthModal() {
  const a = state.auth || {};
  const body = $("#auth-modal-body");
  const accessHtml = (a.model_access || [])
    .map(
      (m) => `
      <div style="display:flex;justify-content:space-between;align-items:center;padding:7px 0;border-bottom:1px solid var(--border)">
        <div>
          <strong>${esc(m.key)}</strong>
          <span class="mono" style="color:var(--muted);font-size:12px;margin-left:6px">${esc(m.repo)}</span>
        </div>
        <div>
          ${
            m.accessible
              ? `<span class="badge ok">ready</span>`
              : `<span class="badge warn">blocked</span>${
                  m.consent_url
                    ? ` <a href="${esc(m.consent_url)}" target="_blank" rel="noreferrer" style="font-size:12px;margin-left:6px">Accept terms →</a>`
                    : ""
                }`
          }
        </div>
      </div>`
    )
    .join("");

  body.innerHTML = `
    ${
      a.authenticated
        ? `<div class="panel" style="margin-bottom:14px;background:var(--surface-2)">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
              <div>
                <div class="eyebrow">Active Session</div>
                <strong>@${esc(a.username)}</strong>
                <span class="badge ok" style="margin-left:6px">${esc(a.source)}</span>
                <span class="mono" style="color:var(--muted);font-size:12px;margin-left:6px">${esc(a.token_masked)}</span>
              </div>
              <button class="danger-btn" id="auth-clear-btn">Disconnect</button>
            </div>
            <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">
              <span class="badge ${a.jobs_available ? "ok" : "warn"}">HF Jobs: ${a.jobs_available ? `${a.hardware_count} flavors` : "unavailable"}</span>
              ${a.can_read_gated !== null && a.can_read_gated !== undefined ? `<span class="badge ${a.can_read_gated ? "ok" : "warn"}">Gated repos: ${a.can_read_gated ? "enabled" : "needs consent/scope"}</span>` : ""}
            </div>
            ${accessHtml ? `<div style="margin-top:12px">${accessHtml}</div>` : ""}
          </div>`
        : `<p>Connect a dedicated <strong>fine-grained</strong> Hugging Face access token to unlock live GPU pricing, 1-click job submission, log streaming, and private adapter exports.</p>`
    }

    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:12px">
      <a class="secondary-btn" href="${esc(a.prefilled_token_url || "https://huggingface.co/settings/tokens/new")}" target="_blank" rel="noreferrer">
        1-Click Create Fine-Grained Token ↗
      </a>
      <span style="font-size:12px;color:var(--muted)">Prefills least-privilege repo + jobs + gated scopes</span>
    </div>

    <details style="margin-bottom:14px">
      <summary style="cursor:pointer;color:var(--accent);font-size:13px">Required fine-grained permissions checklist</summary>
      <ul style="color:var(--muted);font-size:12px;padding-left:18px;margin:8px 0 0">
        <li><code>repo.content.read</code> &amp; <code>repo.write</code> — create private datasets, models, Spaces, and stage UV scripts</li>
        <li><code>job.read</code> &amp; <code>job.write</code> — launch, inspect, stream logs, and cancel HF Jobs</li>
        <li><code>canReadGatedRepos</code> — read gated models like Meta Llama 3.2 (after accepting terms)</li>
        <li><code>user.billing.read</code> — verify account balance/billing status</li>
      </ul>
    </details>

    <form id="auth-form">
      <div class="field" style="margin-bottom:12px">
        <label for="hf-token-input">HF_TOKEN</label>
        <input id="hf-token-input" type="password" placeholder="hf_..." autocomplete="off" required />
      </div>
      <div class="field" style="margin-bottom:14px">
        <label for="hf-persist-select">Storage Mode</label>
        <select id="hf-persist-select">
          <option value="env" selected>Local .env (0600, gitignored — Recommended for UI + CLI + Agents)</option>
          <option value="hf">Local .env + ~/.cache/huggingface/token (share with hf CLI)</option>
          <option value="memory">Session memory only (cleared on server stop)</option>
        </select>
      </div>
      <div id="auth-error" style="color:var(--red);font-size:13px;margin-bottom:10px"></div>
      <div class="row-actions" style="justify-content:flex-end">
        <button type="button" class="secondary-btn" id="auth-cancel-btn">Cancel</button>
        <button type="submit" class="primary-btn" id="auth-submit-btn">Verify &amp; Unlock</button>
      </div>
    </form>
  `;

  $("#auth-cancel-btn").onclick = closeAuthModal;
  const clearBtn = $("#auth-clear-btn");
  if (clearBtn) {
    clearBtn.onclick = async () => {
      state.auth = await api.clearToken();
      renderAuthPill();
      renderAuthModal();
      await refreshPlan();
      render();
      toast("Token removed from local .env and session.");
    };
  }
  $("#auth-form").onsubmit = async (e) => {
    e.preventDefault();
    const tok = $("#hf-token-input").value.trim();
    const persist = $("#hf-persist-select").value;
    const errEl = $("#auth-error");
    const btn = $("#auth-submit-btn");
    errEl.textContent = "";
    btn.disabled = true;
    btn.textContent = "Verifying...";
    try {
      state.auth = await api.setToken(tok, persist, true);
      renderAuthPill();
      closeAuthModal();
      await refreshPlan();
      render();
      toast(`Connected as @${state.auth.username}`);
    } catch (err) {
      errEl.textContent = err.message;
    } finally {
      btn.disabled = false;
      btn.textContent = "Verify & Unlock";
    }
  };
}

// ── State Helpers ─────────────────────────────────────────────────────────

function currentRecipe() {
  return state.recipes.find((r) => r.key === state.selectedRecipe) || state.recipes[0];
}

// A recipe describes an outcome. Its presets bind that outcome to a model and training settings.
function studioModels(models, recipes) {
  const labs = {
    Qwen: ["Alibaba Qwen", "qwen-color.svg"], nvidia: ["NVIDIA", "nvidia-color.svg"],
    "meta-llama": ["Meta", "meta-color.svg"], LiquidAI: ["Liquid AI", "liquid.svg"],
    mistralai: ["Mistral AI"],
  };
  return models.map(model => {
    const [owner, checkpoint] = model.repo.split("/");
    const [lab, logo] = labs[owner] || [owner];
    const jobs = [];
    for (const task of recipes.filter(r => r.mode === "trainable")) {
      const variants = task.presets.filter(p => (p.model_id || task.default_model || task.key) === model.id);
      for (const kind of ["adapter", "course"]) {
        const presets = variants.filter(p => p.kind === kind);
        if (!presets.length) continue;
        const legacy = !task.default_model;
        jobs.push({
          task, presets, kind,
          title: kind === "course" ? "Training Agents course" : legacy ? task.task : task.name,
          description: kind === "course" ? "Run the Hugging Face course pipeline." : legacy ? task.goal : task.task,
        });
      }
    }
    const legacy = recipes.find(r => r.key === model.id && !r.default_model);
    const name = (legacy?.name || checkpoint).replace(/-/g, " ");
    return {...model, lab, logo: logo || legacy?.logo, name, jobs};
  }).sort((a, b) => a.lab.localeCompare(b.lab) || a.name.localeCompare(b.name));
}

function selectJob(model, job, preset = job.presets[0]) {
  if (state.selectedRecipe !== job.task.key || job.kind === "course" || state.form.model_id !== model.id) {
    state.form.custom_filename = state.form.custom_content = null;
  }
  state.selectedRecipe = job.task.key;
  state.dataRecipe = job.task.key;
  state.sampleIdx = 0;
  state.validationResult = null;
  state.selectedPresetId = preset?.id ?? null;
  state.launchConfirm = false;
  state.plan = state.planError = null;
  const defaults = preset || model.jobs.find(j => j.kind === "adapter")?.presets[0];
  Object.assign(state.form, {
    model_id: model.id, method: defaults?.method || "lora", backend: defaults?.backend || "peft",
    flavor: defaults?.flavor || job.task.default_flavor, epochs: defaults?.epochs || 2,
    minutes: defaults?.minutes || 30, budget_usd: defaults?.budget_usd || 5, through: defaults?.through ?? 2,
  });
}

function selectModel(model, initial = false) {
  const job = model.jobs.find(j => initial ? j.presets.some(p => p.id === "qwen-small-intent")
    : j.task.key === state.selectedRecipe && j.kind === "adapter") || model.jobs[0];
  selectJob(model, job);
}

let planVersion = 0;
async function refreshPlan() {
  const version = ++planVersion;
  state.plan = state.planError = null;
  state.launchConfirm = false;
  const spec = currentRecipe();
  if (!spec || spec.mode !== "trainable") {
    state.plan = null;
    state.planError = null;
    return;
  }
  const preset = spec.presets.find((p) => p.id === state.selectedPresetId);
  const payload = {
    recipe: spec.key,
    preset_id: state.selectedPresetId,
    model_id: preset?.kind === "course" ? null : state.form.model_id,
    method: state.form.method,
    backend: state.form.backend,
    flavor: state.form.flavor,
    epochs: Number(state.form.epochs),
    minutes: Number(state.form.minutes),
    budget_usd: Number(state.form.budget_usd),
    through: preset?.kind === "course" ? Number(state.form.through) : null,
    custom_content: preset?.kind === "course" ? null : state.form.custom_content,
    custom_filename: state.form.custom_filename,
  };
  try {
    const next = await api.planJob(payload);
    if (version !== planVersion) return;
    state.plan = next;
    state.planError = null;
  } catch (err) {
    if (version !== planVersion) return;
    state.plan = null;
    state.planError = err.message;
  }
}

async function refreshRuns(sync = false) {
  state.runsLoading = true;
  if (state.tab === "runs") render();
  try {
    state.runs = await api.listJobs(sync);
  } catch (err) {
    toast(err.message);
  } finally {
    state.runsLoading = false;
    if (state.tab === "runs" || state.tab === "evaluate") render();
  }
}

// ── Live Logs SSE Drawer ──────────────────────────────────────────────────

function closeLogsDrawer() {
  if (state.logEventSource) {
    state.logEventSource.close();
    state.logEventSource = null;
  }
  state.activeLogRunId = null;
  $("#logs-drawer").hidden = true;
}

async function openLogsDrawer(runId) {
  closeLogsDrawer();
  state.activeLogRunId = runId;
  $("#logs-drawer-title").textContent = runId;
  $("#logs-drawer-meta").textContent = "Streaming live redacted HF Job logs";
  const out = $("#logs-output");
  out.textContent = "Connecting...\n";
  $("#logs-drawer").hidden = false;

  const es = new EventSource(`/api/v1/jobs/${encodeURIComponent(runId)}/logs/stream`);
  state.logEventSource = es;
  let first = true;
  es.onmessage = (ev) => {
    if (first) {
      out.textContent = "";
      first = false;
    }
    try {
      const msg = JSON.parse(ev.data);
      out.textContent += (msg.line ?? "") + "\n";
      out.scrollTop = out.scrollHeight;
    } catch {}
  };
  es.addEventListener("done", (ev) => {
    try {
      const info = JSON.parse(ev.data);
      $("#logs-drawer-meta").textContent = `Stream ended · stage: ${info.stage}`;
    } catch {}
    es.close();
    state.logEventSource = null;
  });
  es.addEventListener("error", (ev) => {
    if (ev.data) {
      try {
        const info = JSON.parse(ev.data);
        out.textContent += `\n[error] ${info.error}\n`;
      } catch {}
    }
    es.close();
    state.logEventSource = null;
  });
}

// ── Views ─────────────────────────────────────────────────────────────────

function renderNav() {
  $("#nav-tabs").innerHTML = TABS.map(
    (t) => `<button class="${state.tab === t.id ? "active" : ""}" data-tab="${t.id}">${t.label}</button>`
  ).join("");
  document.querySelectorAll("#nav-tabs button").forEach((btn) => {
    btn.onclick = async () => {
      state.tab = btn.dataset.tab;
      render();
      if (state.tab === "runs") await refreshRuns(false);
      if (state.tab === "data") await ensureSamples(state.dataRecipe);
    };
  });
}

const nameFor = r => r.default_model ? r.name : r.task;

function renderReview(selectedModel) {
  const {auth, plan, planError, selectedPresetId} = state;
  const job = selectedModel.jobs.find(j => j.presets.some(p => p.id === selectedPresetId));
  const title = job?.title || nameFor(currentRecipe());
  const isCourse = job?.kind === "course";
  const modelAccess = auth.model_access?.find(m => m.repo === selectedModel.repo);
  const grades = {python:"Python syntax tree", crm:"CRM action", exact:"Exact match", json:"JSON match"};
  return `
        <h2><span>3</span> Review run</h2>
        <strong>${esc(title)}</strong>
        <small>${esc(selectedModel.repo)}</small>
        ${selectedModel.gated && !modelAccess?.accessible ? `<p class="terms">Gated model · <a href="https://huggingface.co/${esc(selectedModel.repo)}" target="_blank" rel="noreferrer">Check access</a></p>` : ""}
        ${planError ? `<p class="studio-error" role="alert">${esc(planError)}</p>` : plan ? `
          <div class="studio-price">
            <strong>${plan.quote.estimated_max_usd != null ? "$" + (Math.ceil(plan.quote.estimated_max_usd * 100) / 100).toFixed(2) : "Unavailable"}</strong>
            <span>${plan.quote.live ? "Live estimate" : "Offline estimate"}</span>
          </div>
          <dl>
            <dt>Hardware</dt><dd>${esc(plan.flavor)}</dd>
            <dt>${isCourse ? "Controller timeout" : "Time limit"}</dt><dd>${plan.minutes} min</dd>
            ${isCourse ? "" : `
              <dt>Method</dt><dd>${esc(plan.method.toUpperCase())} · ${esc(plan.backend.toUpperCase())}</dd>
              <dt>Dataset</dt><dd>${esc(state.form.custom_filename || "Bundled examples")}</dd>
              <dt>Train / test</dt><dd>${plan.train_rows} / ${plan.eval_rows}</dd>
              <dt>Scoring</dt><dd>${esc(grades[plan.metric] || plan.metric)}</dd>`}
            <dt>Admission budget</dt><dd>$${Number(plan.budget_usd).toFixed(2)}</dd>
          </dl>
          <p>${isCourse ? esc(plan.quote.note) : "Compute at the full time limit. Actual runtime and billing may vary."}</p>
          ${plan.course_steps.length ? `<details><summary>Step limits</summary>${plan.course_steps.map(step => `<p>${esc(step.name)} · ${esc(step.flavor)} · ${esc(step.timeout)} · $${esc(step.max_usd || "0")}</p>`).join("")}</details>` : ""}
          ${plan.warnings.map(w => `<p class="terms">${esc(w)}</p>`).join("")}
                    ${
                      !auth.authenticated
                        ? `<button class="primary-btn" style="width:100%" id="panel-unlock-btn">Connect Hugging Face</button>`
                        : !plan.quote.live ? `<button disabled>Live pricing required</button>` : !plan.quote.within_budget
                        ? `<button class="primary-btn" style="width:100%" disabled>Increase budget to $${Number(plan.quote.estimated_max_usd).toFixed(2)} or more</button>`
                        : !state.launchConfirm
                        ? `<button class="primary-btn" style="width:100%" id="arm-launch-btn">Review paid run</button>`
                        : `<div style="padding:12px;border-radius:10px;border:1px solid var(--amber);background:var(--amber-dim)">
                            <strong style="display:block;margin-bottom:4px">Confirm Paid Cloud Submission</strong>
                            <p style="font-size:12px;margin-bottom:10px">${isCourse ? "Creates a private controller Space and submits sequential child jobs under" : "Creates private Hub dataset and model repos under"} <code>@${esc(auth.username)}</code> and submits a <code>${esc(plan.flavor)}</code> HF Job (${plan.minutes}m timeout).</p>
                            <div class="row-actions">
                              <button class="primary-btn" id="confirm-launch-btn" ${state.launching ? "disabled" : ""}>${state.launching ? "Submitting..." : "Confirm & Submit Paid Job"}</button>
                              <button class="secondary-btn" id="cancel-launch-btn">Cancel</button>
                            </div>
                          </div>`
                    }
                  `
                  : `<p>Checking plan…</p>`
        }
        ${plan ? `<details class="cli-details"><summary>CLI command</summary>
            <pre id="cli-mirror-code">${esc(plan.quote.live && plan.quote.within_budget ? plan.paid_cli_command : plan.cli_command)}</pre>
            <button class="ghost-btn" id="copy-cli-btn">Copy command</button>
          </details>` : ""}
  `;
}

function renderLaunchView() {
  const models = state.models || [];
  const selectedModel = models.find(m => m.id === state.form.model_id);
  if (!selectedModel) return '<p role="alert">No training jobs available. Check the model catalog and reload.</p>';
  const spec = currentRecipe();
  const preset = spec.presets.find(p => p.id === state.selectedPresetId);
  const isCourse = preset?.kind === "course";
  const auth = state.auth || {};
  const active = selectedModel.jobs.find(j => j.presets.includes(preset));
  const modified = preset && (isCourse ? state.form.through !== preset.through :
    preset.method !== state.form.method || preset.backend !== state.form.backend);
  const other = state.recipes.filter(r => r.mode === "trainable" &&
    !selectedModel.jobs.some(j => j.task.key === r.key && j.kind === "adapter"));
  return `
    <div class="section-head studio-title">
      <h1>Configure a training run</h1>
      <span>${auth.authenticated ? "Private Hugging Face Jobs" : "Offline preview · Connect for live pricing"}</span>
    </div>
    <div class="studio">
      <section class="panel studio-models" aria-labelledby="model-step">
        <h2 id="model-step"><span>1</span> Base model</h2>
        <select id="f-model" aria-labelledby="model-step">
          ${models.map(m => `<option value="${esc(m.id)}" ${m === selectedModel ? "selected" : ""}>${esc(m.lab)} · ${esc(m.name)}${m.gated ? " (gated)" : ""}</option>`).join("")}
        </select>
        <div class="model-list">
          ${models.map(m => `
            <button class="model-card" data-model="${esc(m.id)}" aria-pressed="${m === selectedModel}">
              ${m.logo ? `<img class="model-logo" src="/assets/${esc(m.logo)}" alt="">` : `<span class="model-logo">${esc(m.lab[0])}</span>`}
              <span><strong>${esc(m.name)}</strong><small>${esc(m.lab)} · ${m.jobs.length} jobs${m.gated ? " · Gated" : ""}</small></span>
            </button>`).join("")}
        </div>
        <a class="studio-link" href="https://huggingface.co/${esc(selectedModel.repo)}" target="_blank" rel="noreferrer">View model card</a>
      </section>
      <section class="panel studio-jobs" aria-labelledby="job-step">
        <h2 id="job-step"><span>2</span> Training job</h2>
        <div class="job-list">
          ${selectedModel.jobs.map(j => `
            <button class="job-card" data-job="${esc(j.presets[0].id)}" aria-pressed="${active === j}">
              <span><strong>${esc(j.title)}</strong><small>${esc(j.description)}</small></span>
            </button>`).join("")}
        </div>
        ${!isCourse && !state.form.custom_filename ? `<div id="job-example" data-task="${esc(spec.key)}" hidden></div>` : ""}
        ${other.length ? `<details class="other-jobs" ${active ? "" : "open"}><summary>Custom pairing</summary>
          <p>These tasks have no preset for this model. Verify compatibility before paying.</p>
          <select id="other-task" aria-label="Other training task"><option disabled ${active ? "selected" : ""}>Choose another task</option>
            ${other.map(r => `<option value="${esc(r.key)}" ${r === spec ? "selected" : ""}>${esc(nameFor(r))}</option>`).join("")}
          </select></details>` : ""}
        ${active?.presets.length > 1 ? `<div class="field variant">
          <label for="f-variant">Training preset</label>
          <select id="f-variant">${modified ? '<option selected disabled>Custom settings</option>' : ""}${active.presets.map(p => `<option value="${esc(p.id)}" ${!modified && p === preset ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</select>
          ${modified ? "" : `<small>${esc(preset.summary)}</small>`}</div>` : ""}
        <details class="studio-settings" ${state.settingsOpen || isCourse ? "open" : ""}>
          <summary>${isCourse ? "Course settings" : "Dataset and training settings"}</summary>
              ${
                isCourse
                  ? `<div class="form-grid">
                      <div class="field">
                        <label for="f-budget">Total admission budget (USD)</label>
                        <input id="f-budget" type="number" min="0.01" step="0.01" value="${esc(state.form.budget_usd)}" />
                      </div>
                      <div class="field">
                        <label for="f-through">Course Units (0..7)</label>
                        <select id="f-through">
                          ${[0, 1, 2, 4, 7]
                            .map((u) => `<option value="${u}" ${Number(state.form.through) === u ? "selected" : ""}>Through Unit ${u}</option>`)
                            .join("")}
                        </select>
                      </div>
                    </div>`
                  : `<div class="form-grid">
                      <div class="field">
                        <label for="f-method">Method</label>
                        <select id="f-method">
                          ${state.catalog.backends[state.form.backend].filter(v => selectedModel.methods.includes(v))
                            .map((v) => `<option value="${v}" ${state.form.method === v ? "selected" : ""}>${v.toUpperCase()}</option>`)
                            .join("")}
                        </select>
                      </div>
                      <div class="field">
                        <label for="f-backend">Backend</label>
                        <select id="f-backend">
                          <option value="peft" ${state.form.backend === "peft" ? "selected" : ""}>PEFT</option>
                          <option value="trl" ${state.form.backend === "trl" ? "selected" : ""}>TRL</option>
                        </select>
                      </div>
                      <div class="field">
                        <label for="f-flavor">GPU</label>
                        <select id="f-flavor">
                          ${FLAVORS.map((f) => `<option value="${f}" ${state.form.flavor === f ? "selected" : ""}>${f}</option>`).join("")}
                        </select>
                      </div>
                      <div class="field">
                        <label for="f-epochs">Epochs</label>
                        <input id="f-epochs" type="number" min="1" max="5" value="${esc(state.form.epochs)}" />
                      </div>
                      <div class="field">
                        <label for="f-minutes">Timeout (min)</label>
                        <input id="f-minutes" type="number" min="5" max="120" value="${esc(state.form.minutes)}" />
                      </div>
                      <div class="field">
                        <label for="f-budget">Admission budget (USD)</label>
                        <input id="f-budget" type="number" min="0.01" step="0.01" value="${esc(state.form.budget_usd)}" />
                      </div>
                    </div>

                    <div class="upload-zone">
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
                        <div>
                          <strong style="font-size:13px">Dataset: ${state.form.custom_filename ? esc(state.form.custom_filename) : `Bundled ${esc(spec.key)} starter kit`}</strong>
                          <div style="font-size:12px;color:var(--muted)">Choose JSONL or CSV with id, split, prompt and target.${state.form.method === "dpo" ? " Include rejected for training rows." : ""}</div>
                        </div>
                        <div class="row-actions">
                          <input type="file" id="custom-ds-file" accept=".jsonl,.csv" style="width:auto;font-size:12px" />
                          ${state.form.custom_filename ? `<button class="ghost-btn" id="clear-custom-ds">Reset</button>` : ""}
                        </div>
                      </div>
                    </div>`
              }
        </details>
      </section>
      <aside class="panel studio-review" aria-live="polite">${renderReview(selectedModel)}</aside>
    </div>
  `;
}

function renderRunsView() {
  const rows = state.runs
    .map((r) => {
      const stageUpper = String(r.stage || "").toUpperCase();
      const cls =
        stageUpper === "COMPLETED"
          ? "ok"
          : ["FAILED", "ERROR", "CANCELED", "CANCELLED", "TIMEOUT"].includes(stageUpper)
          ? "err"
          : "warn";
      const isTerminal = ["COMPLETED", "FAILED", "ERROR", "CANCELED", "CANCELLED", "TIMEOUT", "DELETED"].includes(stageUpper);
      return `
        <tr>
          <td>
            <div class="mono" style="font-weight:600">${esc(r.run_id)}</div>
            <div style="font-size:12px;color:var(--muted)">${esc(r.model_repo)}</div>
          </td>
          <td><span class="badge ${cls}">${esc(r.stage)}</span></td>
          <td class="mono">${r.evaluation ? `${(100*r.evaluation.score).toFixed(1)}% · Δ ${(100*r.evaluation.gain).toFixed(1)} pp<br>${esc(r.evaluation.decision)} · n=${r.evaluation.n}` : "—"}</td>
          <td>${esc(r.method)} <span class="badge">${esc(r.backend)}</span></td>
          <td class="mono">${esc(r.flavor)} · ${r.timeout_minutes}m</td>
          <td class="mono">${r.estimated_max_compute_usd ? `$${r.estimated_max_compute_usd}` : "-"}</td>
          <td>
            <div class="row-actions">
              ${r.job_id ? `<button class="secondary-btn" data-logs="${esc(r.run_id)}">Logs</button>` : ""}
              ${r.job_url ? `<a class="ghost-btn" href="${esc(r.job_url)}" target="_blank" rel="noreferrer">HF Job ↗</a>` : ""}
              ${r.output_url ? `<a class="ghost-btn" href="${esc(r.output_url)}" target="_blank" rel="noreferrer">Repo ↗</a>` : ""}
              ${!isTerminal && r.job_id ? `<button class="danger-btn" data-cancel="${esc(r.run_id)}">Cancel</button>` : ""}
              ${r.kind === "adapter" && stageUpper === "COMPLETED" && !r.report_path ? `<button class="primary-btn" data-export="${esc(r.run_id)}">Export</button>` : ""}
              ${r.report_path ? `<button class="primary-btn" data-open-report="${esc(r.run_id)}">Report →</button>` : ""}
            </div>
          </td>
        </tr>`;
    })
    .join("");

  return `
    <div class="section-head">
      <div>
        <div class="eyebrow">Run Registry &amp; Live Monitor</div>
        <h1>Training Jobs</h1>
      </div>
      <div class="row-actions">
        <button class="secondary-btn" id="sync-runs-btn" ${state.runsLoading ? "disabled" : ""}>${state.runsLoading ? "Syncing..." : "Sync with HF Jobs"}</button>
      </div>
    </div>

    <section class="panel">
      ${
        state.runs.length === 0
          ? `<p style="margin:0">No runs recorded yet. Launch a preset from the <strong>Launch</strong> tab or run <code>uv run train jobs run --preset qwen-lora-quick --paid --plan-id PLAN_ID --idempotency-key run-1</code>.</p>`
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Run / Model</th>
                    <th>Stage</th>
                    <th>Score / gain</th>
                    <th>Method</th>
                    <th>Hardware</th>
                    <th>Max Est.</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>${rows}</tbody>
              </table>
            </div>`
      }
    </section>
  `;
}

function renderEvaluateView() {
  const exportedRuns = state.runs.filter((r) => r.report_path);
  const r = state.report;
  let reportHtml = "";

  if (r) {
    const gainPp = ((r.candidate - r.baseline) * 100).toFixed(1);
    const ciLo = (r.interval[0] * 100).toFixed(1);
    const ciHi = (r.interval[1] * 100).toFixed(1);

    let sparkline = "";
    if (Array.isArray(r.loss) && r.loss.length > 1) {
      const hi = Math.max(...r.loss);
      const lo = Math.min(...r.loss);
      const pts = r.loss
        .map((v, i) => `${(6 + (i * 488) / (r.loss.length - 1)).toFixed(1)},${(104 - (92 * (v - lo)) / (hi - lo || 1)).toFixed(1)}`)
        .join(" ");
      sparkline = `
        <div class="divider"></div>
        <div class="eyebrow">Training Loss · ${r.loss.length} updates</div>
        <svg class="loss-chart" viewBox="0 0 500 124">
          <polyline fill="none" stroke="var(--accent)" stroke-width="2" points="${pts}" />
          <text x="6" y="120">Step 1</text>
          <text x="330" y="120">Range ${lo.toFixed(3)} – ${hi.toFixed(3)}</text>
        </svg>`;
    }

    const entries = Object.entries(r.by_id || {}).filter(([, pair]) => {
      if (state.reportFilter === "improved") return pair[1] > pair[0];
      if (state.reportFilter === "regressed") return pair[1] < pair[0];
      return true;
    });

    reportHtml = `
      <div class="two-col" style="margin-top:16px">
        <section class="panel">
          <div class="eyebrow">Paired Comparison · ${r.n} held-out cases</div>
          <h2>${esc(r.metric || "Paired Score")}</h2>
          <div class="bar-row">
            <span>Baseline</span>
            <div class="bar-track"><div class="bar-fill" style="width:${(r.baseline * 100).toFixed(1)}%;background:var(--blue)"></div></div>
            <strong class="mono">${(r.baseline * 100).toFixed(1)}%</strong>
          </div>
          <div class="bar-row">
            <span>Candidate</span>
            <div class="bar-track"><div class="bar-fill" style="width:${(r.candidate * 100).toFixed(1)}%;background:var(--accent)"></div></div>
            <strong class="mono">${(r.candidate * 100).toFixed(1)}%</strong>
          </div>
          <div class="quote-box">
            <div><div class="metric-val" style="color:var(--accent)">${r.better}</div><div class="metric-lbl">Improved</div></div>
            <div><div class="metric-val">${r.tied}</div><div class="metric-lbl">Tied</div></div>
            <div><div class="metric-val" style="color:var(--red)">${r.worse}</div><div class="metric-lbl">Regressed</div></div>
          </div>
        </section>

        <section class="panel">
          <div class="eyebrow">Net Gain (Bootstrap 95% CI)</div>
          <h2>${Number(gainPp) >= 0 ? "+" : ""}${gainPp} pp</h2>
          <p class="mono" style="font-size:13px">Interval: [${ciLo}, ${ciHi}] pp</p>
          <p style="font-size:13px">${esc(r.warning || "")}</p>
          ${sparkline}
        </section>
      </div>

      <section class="panel" style="margin-top:16px">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px">
          <h3 style="margin:0">Per-Case Outcomes</h3>
          <div class="row-actions">
            ${["all", "improved", "regressed"]
              .map((f) => `<button class="secondary-btn ${state.reportFilter === f ? "active" : ""}" data-rfilter="${f}">${f}</button>`)
              .join("")}
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Row ID</th><th>Baseline</th><th>Candidate</th><th>Outcome</th></tr></thead>
            <tbody>
              ${entries
                .map(([id, pair]) => {
                  const outcome =
                    pair[1] > pair[0]
                      ? `<span class="badge ok">improved</span>`
                      : pair[1] < pair[0]
                      ? `<span class="badge err">regressed</span>`
                      : `<span class="badge">tied</span>`;
                  return `<tr><td class="mono">${esc(id)}</td><td>${pair[0]}</td><td>${pair[1]}</td><td>${outcome}</td></tr>`;
                })
                .join("")}
            </tbody>
          </table>
        </div>
      </section>
    `;
  }

  return `
    <div class="section-head">
      <div>
        <div class="eyebrow">Paired Evaluation &amp; Local Compare</div>
        <h1>Did fine-tuning improve accuracy?</h1>
      </div>
      <div class="row-actions">
        <button class="secondary-btn" id="load-sample-report-btn">Load Sample Report</button>
      </div>
    </div>

    <section class="panel">
      <div class="form-grid">
        <div class="field">
          <label for="eval-run-select">Exported Run</label>
          <select id="eval-run-select">
            <option value="">Select exported run...</option>
            ${exportedRuns.map((x) => `<option value="${esc(x.run_id)}">${esc(x.run_id)} (${esc(x.recipe)})</option>`).join("")}
          </select>
        </div>
        <div class="field" style="grid-column: span 2">
          <label for="eval-report-file">Or Import Local report.json</label>
          <input id="eval-report-file" type="file" accept=".json" />
        </div>
      </div>
    </section>

    ${reportHtml}

    ${
      exportedRuns.length > 0
        ? `<section class="panel" style="margin-top:16px">
            <div class="eyebrow">Local Inference Check</div>
            <h2>Compare Base vs. Exported Adapter</h2>
            <div class="form-grid" style="grid-template-columns:1fr 2fr">
              <div class="field">
                <label for="cmp-target">Run ID</label>
                <select id="cmp-target">
                  ${exportedRuns.map((x) => `<option value="${esc(x.run_id)}" ${state.compareTarget === x.run_id ? "selected" : ""}>${esc(x.run_id)}</option>`).join("")}
                </select>
              </div>
              <div class="field">
                <label for="cmp-prompt">Prompt</label>
                <input id="cmp-prompt" type="text" placeholder="Enter a task prompt..." value="${esc(state.comparePrompt)}" />
              </div>
            </div>
            <div style="margin-top:12px">
              <button class="primary-btn" id="cmp-run-btn" ${state.compareLoading ? "disabled" : ""}>${state.compareLoading ? "Running local comparison..." : "Run Local Comparison"}</button>
            </div>
            ${
              state.compareResult
                ? `<div class="two-col" style="margin-top:14px">
                    <div><div class="eyebrow">Baseline</div><pre>${esc(state.compareResult.baseline)}</pre></div>
                    <div><div class="eyebrow">Fine-Tuned Adapter</div><pre>${esc(state.compareResult.adapter)}</pre></div>
                  </div>`
                : ""
            }
          </section>`
        : ""
    }
  `;
}

function renderDataView() {
  const rows = state.samples[state.dataRecipe] || [];
  const row = rows[state.sampleIdx % Math.max(1, rows.length)];
  const val = state.validationResult;
  const sm = state.smokeResult;

  return `
    <div class="section-head">
      <div>
        <div class="eyebrow">Dataset Inspector &amp; Offline Verification</div>
        <h1>Inspect data &amp; verify pipeline locally</h1>
      </div>
    </div>

    <div class="two-col">
      <section class="panel">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:12px">
          <div class="field" style="min-width:180px">
            <label for="data-recipe-sel">Training or evaluation task</label>
            <select id="data-recipe-sel">
              ${state.recipes.map((r) => `<option value="${esc(r.key)}" ${state.dataRecipe === r.key ? "selected" : ""}>${esc(nameFor(r))} (${esc(r.key)})</option>`).join("")}
            </select>
          </div>
          <div class="row-actions" style="margin-top:16px">
            <button class="secondary-btn" id="sample-next-btn">Next Row (${rows.length ? `${(state.sampleIdx % rows.length) + 1}/${rows.length}` : "0"})</button>
            <button class="secondary-btn" id="sample-dl-btn">Download JSONL</button>
          </div>
        </div>
        ${
          row
            ? `
              <div style="margin-bottom:8px">
                <span class="badge">${esc(row.id)}</span>
                <span class="badge ${row.split === "eval" ? "ok" : ""}">${esc(row.split)}</span>
              </div>
              ${row.image ? `<img class="chart-img" src="/recipe-assets/${esc(state.dataRecipe)}/${esc(row.image)}" alt="Chart example" />` : ""}
              <div class="eyebrow">Prompt</div>
              <pre>${esc(row.prompt)}</pre>
              <div class="eyebrow" style="margin-top:12px">Reference Target</div>
              <pre>${esc(row.target)}</pre>
            `
            : `<p>Loading starter examples...</p>`
        }
      </section>

      <div>
        <section class="panel">
          <div class="eyebrow">Server-Side Validator</div>
          <h2>Validate Custom JSONL / CSV</h2>
          <p>Checks required columns, both splits, duplicate prompts/IDs, reference target syntax, and common secret token patterns.</p>
          <div class="form-grid" style="grid-template-columns:1fr 1fr">
            <div class="field">
              <label for="val-method">Method</label>
              <select id="val-method">
                <option value="lora">LoRA / QLoRA</option>
                <option value="dpo">DPO (requires rejected)</option>
              </select>
            </div>
            <div class="field">
              <label for="val-file">File</label>
              <input id="val-file" type="file" accept=".jsonl,.csv" />
            </div>
          </div>
          ${
            val
              ? `<div style="margin-top:12px">
                  <span class="badge ${val.valid ? "ok" : "err"}">${val.valid ? `Valid · ${val.train_rows} train / ${val.eval_rows} eval` : "Invalid"}</span>
                  ${val.data_sha256 ? `<div class="mono" style="font-size:11px;color:var(--muted);margin-top:6px">sha256: ${esc(val.data_sha256)}</div>` : ""}
                  ${(val.errors || []).map((e) => `<div style="color:var(--red);font-size:13px;margin-top:6px">${esc(e)}</div>`).join("")}
                </div>`
              : ""
          }
        </section>

        <section class="panel">
          <div class="eyebrow">Zero-Spend Local Verification</div>
          <h2>Offline CPU Smoke Test</h2>
          <p>Trains, saves, reloads, and generates from a miniature random-weight Qwen3 LoRA adapter locally on CPU. No token or GPU spend required.</p>
          <button class="primary-btn" id="run-smoke-btn" ${state.smokeRunning ? "disabled" : ""}>${state.smokeRunning ? "Running miniature Qwen3..." : "Run CPU Smoke Test"}</button>
          ${sm ? `<pre style="margin-top:12px">${esc(JSON.stringify(sm, null, 2))}</pre>` : ""}
        </section>
      </div>
    </div>
  `;
}

async function ensureSamples(key) {
  if (!state.samples[key]) {
    try {
      const res = await api.getSamples(key, 50);
      state.samples[key] = res.rows || [];
    } catch {}
  }
  render();
}

// ── Event Binding & Render Loop ───────────────────────────────────────────

function render() {
  renderNav();
  renderAuthPill();
  const root = $("#view-root");
  if (state.tab === "launch") {
    root.innerHTML = renderLaunchView();
    bindLaunchEvents();
  } else if (state.tab === "runs") {
    root.innerHTML = renderRunsView();
    bindRunsEvents();
  } else if (state.tab === "evaluate") {
    root.innerHTML = renderEvaluateView();
    bindEvaluateEvents();
  } else if (state.tab === "data") {
    root.innerHTML = renderDataView();
    bindDataEvents();
  }
}

async function showJobExample(node) {
  const key = node.dataset.task;
  try {
    const rows = state.samples[key] || (await api.getSamples(key, 5)).rows;
    const sample = rows.find(row => row.split === "train");
    if (!sample || !node.isConnected) return;
    node.innerHTML = `<span>Example input</span><p>${esc(sample.prompt)}</p>
      <span>Expected output</span><code>${esc(sample.target)}</code>`;
    node.hidden = false;
  } catch {
    // Planning errors are reported in the review panel.
  }
}

function bindLaunchEvents() {
  const example = $("#job-example");
  if (example) showJobExample(example);
  const model = state.models?.find(m => m.id === state.form.model_id);
  if (!model) return;
  const params = new URLSearchParams({mode: "quick", model: model.id});
  if (state.selectedPresetId) params.set("job", state.selectedPresetId);
  $("#mode-link").href = "?" + params;
  const update = async (focus) => {
    const pending = refreshPlan();
    const version = planVersion;
    render();
    if (focus) $(focus)?.focus({preventScroll:true});
    await pending;
    if (version !== planVersion) return;
    if (state.tab !== "launch") return;
    // Keep focus and edits in the controls while a live quote arrives.
    const selected = state.models.find(m => m.id === state.form.model_id);
    $(".studio-review").innerHTML = renderReview(selected);
    bindReviewEvents();
  };
  $("#f-model").onchange = e => {
    selectModel(state.models.find(m => m.id === e.target.value));
    update("#f-model");
  };
  document.querySelectorAll("[data-model]").forEach(btn => {
    btn.onclick = () => {
      if (btn.getAttribute("aria-pressed") === "true") return;
      selectModel(state.models.find(m => m.id === btn.dataset.model));
      update(`[data-model="${CSS.escape(btn.dataset.model)}"]`);
    };
  });
  document.querySelectorAll("[data-job]").forEach(btn => {
    btn.onclick = () => {
      if (btn.getAttribute("aria-pressed") === "true") return;
      selectJob(model, model.jobs.find(j => j.presets[0].id === btn.dataset.job));
      update(`[data-job="${CSS.escape(btn.dataset.job)}"]`);
    };
  });
  $("#other-task")?.addEventListener("change", e => {
    const task = state.recipes.find(r => r.key === e.target.value);
    selectJob(model, {task, presets:[], kind:"adapter"});
    update("#other-task");
  });
  $("#f-variant")?.addEventListener("change", e => {
    const job = model.jobs.find(j => j.presets.some(p => p.id === e.target.value));
    selectJob(model, job, job.presets.find(p => p.id === e.target.value));
    update("#f-variant");
  });
  $(".studio-settings").ontoggle = e => {
    if (e.target.isConnected) state.settingsOpen = e.target.open;
  };
  const bindField = (id, key, num = false) => {
    const el = $(id);
    if (!el) return;
    el.onchange = async () => {
      state.form[key] = num ? Number(el.value) : el.value;
      if (key === "backend") {
        const supported = state.catalog.backends[state.form.backend].filter(v => model.methods.includes(v));
        if (!supported.includes(state.form.method)) state.form.method = supported[0];
      }
      update(id);
    };
  };
  bindField("#f-method", "method");
  bindField("#f-backend", "backend");
  bindField("#f-flavor", "flavor");
  bindField("#f-epochs", "epochs", true);
  bindField("#f-minutes", "minutes", true);
  bindField("#f-budget", "budget_usd", true);
  bindField("#f-through", "through", true);

  $("#custom-ds-file")?.addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const version = ++planVersion;
    state.launchConfirm = false;
    state.plan = null;
    $(".studio-review").textContent = "Reading dataset…";
    try {
      const content = await file.text();
      if (version !== planVersion) return;
      if (!content.trim()) throw Error("The dataset is empty.");
      state.form.custom_content = content;
      state.form.custom_filename = file.name;
    } catch (err) {
      if (version !== planVersion) return;
      toast(err.message);
    }
    update();
  });

  $("#clear-custom-ds")?.addEventListener("click", () => {
    state.form.custom_content = state.form.custom_filename = null;
    update();
  });
  bindReviewEvents();
}

function bindReviewEvents() {
  $("#panel-unlock-btn")?.addEventListener("click", openAuthModal);
  $("#copy-cli-btn")?.addEventListener("click", async () => {
    const text = $("#cli-mirror-code")?.textContent || "";
    try {
      await navigator.clipboard.writeText(text);
      toast("Copied CLI command.");
    } catch {
      toast("Select and copy the command manually.");
    }
  });

  $("#arm-launch-btn")?.addEventListener("click", () => {
    state.launchConfirm = true;
    render();
  });

  $("#cancel-launch-btn")?.addEventListener("click", () => {
    state.launchConfirm = false;
    render();
  });

  $("#confirm-launch-btn")?.addEventListener("click", async () => {
    const spec = currentRecipe();
    const preset = spec.presets.find((p) => p.id === state.selectedPresetId);
    state.launching = true;
    render();
    try {
      const rec = await api.runJob({
        recipe: spec.key,
        preset_id: state.selectedPresetId,
        model_id: preset?.kind === "course" ? null : state.form.model_id,
        method: state.form.method,
        backend: state.form.backend,
        flavor: state.form.flavor,
        epochs: Number(state.form.epochs),
        minutes: Number(state.form.minutes),
        budget_usd: Number(state.form.budget_usd),
        through: preset?.kind === "course" ? Number(state.form.through) : null,
        custom_content: preset?.kind === "course" ? null : state.form.custom_content,
        custom_filename: state.form.custom_filename,
        paid: true,
        plan_id: state.plan.plan_id,
        idempotency_key: state.plan.plan_id,
      });
      state.launchConfirm = false;
      toast(`Submitted ${rec.run_id}`);
      state.tab = "runs";
      await refreshRuns(false);
    } catch (err) {
      toast(err.message);
    } finally {
      state.launching = false;
      render();
    }
  });
}

function bindRunsEvents() {
  $("#sync-runs-btn")?.addEventListener("click", () => refreshRuns(true));
  document.querySelectorAll("[data-logs]").forEach((btn) => {
    btn.onclick = () => openLogsDrawer(btn.dataset.logs);
  });
  document.querySelectorAll("[data-cancel]").forEach((btn) => {
    btn.onclick = async () => {
      if (!confirm(`Cancel HF Job for ${btn.dataset.cancel}?`)) return;
      try {
        await api.cancelJob(btn.dataset.cancel);
        toast(`Cancellation requested for ${btn.dataset.cancel}. Check provider status.`);
        await refreshRuns(false);
      } catch (err) {
        toast(err.message);
      }
    };
  });
  document.querySelectorAll("[data-export]").forEach((btn) => {
    btn.onclick = async () => {
      btn.disabled = true;
      btn.textContent = "Exporting...";
      try {
        await api.exportJob(btn.dataset.export);
        toast(`Exported adapter for ${btn.dataset.export}`);
        await refreshRuns(false);
      } catch (err) {
        toast(err.message);
        btn.disabled = false;
        btn.textContent = "Export";
      }
    };
  });
  document.querySelectorAll("[data-open-report]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        state.report = await api.getReport(btn.dataset.openReport);
        state.tab = "evaluate";
        render();
      } catch (err) {
        toast(err.message);
      }
    };
  });
}

function bindEvaluateEvents() {
  $("#load-sample-report-btn")?.addEventListener("click", async () => {
    try {
      state.report = await api.exampleReport();
      render();
    } catch (err) {
      toast(err.message);
    }
  });
  $("#eval-run-select")?.addEventListener("change", async (e) => {
    if (!e.target.value) return;
    try {
      state.report = await api.getReport(e.target.value);
      render();
    } catch (err) {
      toast(err.message);
    }
  });
  $("#eval-report-file")?.addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const parsed = JSON.parse(await file.text());
      state.report = await api.parseReport(parsed);
      render();
    } catch (err) {
      toast("Invalid report.json: " + err.message);
    }
  });
  document.querySelectorAll("[data-rfilter]").forEach((btn) => {
    btn.onclick = () => {
      state.reportFilter = btn.dataset.rfilter;
      render();
    };
  });
  $("#cmp-run-btn")?.addEventListener("click", async () => {
    const target = $("#cmp-target")?.value;
    const prompt = $("#cmp-prompt")?.value?.trim();
    if (!target || !prompt) return toast("Enter a prompt to compare.");
    state.compareTarget = target;
    state.comparePrompt = prompt;
    state.compareLoading = true;
    render();
    try {
      state.compareResult = await api.compareAdapter(target, prompt);
    } catch (err) {
      toast(err.message);
    } finally {
      state.compareLoading = false;
      render();
    }
  });
}

function bindDataEvents() {
  $("#data-recipe-sel")?.addEventListener("change", async (e) => {
    state.dataRecipe = e.target.value;
    state.sampleIdx = 0;
    await ensureSamples(state.dataRecipe);
  });
  $("#sample-next-btn")?.addEventListener("click", () => {
    state.sampleIdx += 1;
    render();
  });
  $("#sample-dl-btn")?.addEventListener("click", () => {
    const rows = state.samples[state.dataRecipe] || [];
    const text = rows.map((r) => JSON.stringify(r)).join("\n") + "\n";
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "application/jsonl" }));
    a.download = `${state.dataRecipe}.jsonl`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  });
  $("#val-file")?.addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const method = $("#val-method")?.value || "lora";
    state.validationResult = await api.validateData({
      recipe: state.dataRecipe,
      method,
      content: await file.text(),
      filename: file.name,
    });
    render();
  });
  $("#run-smoke-btn")?.addEventListener("click", async () => {
    state.smokeRunning = true;
    state.smokeResult = null;
    render();
    try {
      state.smokeResult = await api.runSmoke();
      toast("Offline CPU smoke test passed.");
    } catch (err) {
      toast(err.message);
    } finally {
      state.smokeRunning = false;
      render();
    }
  });
}

// ── Boot ──────────────────────────────────────────────────────────────────

async function init() {
  initTheme();
  const requested = new URLSearchParams(location.search).get("mode");
  const selected = requested || localStorage.getItem("mt-mode") || "quick";
  const mode = ["quick", "stanford", "studio", "evaluate"].includes(selected) ? selected : "quick";
  localStorage.setItem("mt-mode", mode);
  document.documentElement.dataset.mode = mode;
  document.querySelector(`.mode-nav [data-mode="${mode}"]`).setAttribute("aria-current", "page");
  if (mode === "studio") {
    $("#mode-link").id = "mode-studio-link";
    $("#mode-quick-link").id = "mode-link";
  }
  if (mode === "stanford") {
    document.body.classList.add("stanford-mode");
    const {stanford} = await import("./stanford.js");
    return stanford();
  }
if (mode === "quick") {
    document.body.classList.add("quick-mode");
    const {quick} = await import("./quick.js");
    return quick();
  }
  if (mode === "evaluate") {
  if (mode === "evaluate") {
    document.body.classList.add("evaluate-mode");
    const {evaluate} = await import("./evaluate.js");
    return evaluate();
  }
  $("#mode-link").href = "?mode=quick";
  $("#mode-link").textContent = "Quick mode";
  $("#auth-pill").onclick = openAuthModal;
  $("#auth-modal-close").onclick = closeAuthModal;
  $("#auth-modal").onclick = (e) => {
    if (e.target.id === "auth-modal") closeAuthModal();
  };
  $("#logs-drawer-close").onclick = closeLogsDrawer;
  $("#logs-drawer").onclick = (e) => {
    if (e.target.id === "logs-drawer") closeLogsDrawer();
  };
  $("#logs-refresh-btn").onclick = () => {
    if (state.activeLogRunId) openLogsDrawer(state.activeLogRunId);
  };

  try {
    const [auth, recipes, runs, catalog] = await Promise.all([
      api.authStatus(),
      api.listRecipes(),
      api.listJobs(false),
      api.catalog(),
    ]);
    state.catalog = catalog;
    state.auth = auth;
    state.recipes = recipes;
    state.runs = runs;
    state.models = studioModels(catalog.models, recipes).filter(m => m.jobs.length);
    if (state.models.length) {
      const params = new URLSearchParams(location.search);
      const initial = state.models.find(m => m.id === params.get("model")) ||
        state.models.find(m => m.id === "qwen-small") || state.models[0];
      const job = initial.jobs.find(j => j.presets.some(p => p.id === params.get("job")));
      if (job) selectJob(initial, job, job.presets.find(p => p.id === params.get("job")));
      else selectModel(initial, true);
      await refreshPlan();
    }
  } catch (err) {
    toast("Failed to connect to local API: " + err.message);
  }
  render();
}

init();
