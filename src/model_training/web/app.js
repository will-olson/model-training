import { api } from "./api.js";

const TABS = [
  { id: "launch", label: "Launch" },
  { id: "runs", label: "Runs" },
  { id: "evaluate", label: "Evaluate" },
  { id: "data", label: "Data & Smoke" },
];

const FLAVORS = ["l4x1", "a10g-small", "a10g-large", "a100-large", "h200", "h200x2", "t4-small", "t4-medium"];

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

function applyPreset(recipeKey, presetId = null) {
  state.selectedRecipe = recipeKey;
  const spec = currentRecipe();
  state.form.model_id = spec.default_model || recipeKey;
  const preset =
    (presetId && spec.presets.find((p) => p.id === presetId)) ||
    spec.presets[0] ||
    null;
  state.selectedPresetId = preset ? preset.id : null;
  state.launchConfirm = false;
  if (preset) {
    state.form.model_id = preset.model_id || state.form.model_id;
    state.form.method = preset.method;
    state.form.backend = preset.backend;
    state.form.flavor = preset.flavor;
    state.form.epochs = preset.epochs;
    state.form.minutes = preset.minutes;
    state.form.budget_usd = preset.budget_usd;
    state.form.through = preset.through ?? 2;
  } else {
    state.form.flavor = spec.default_flavor;
  }
}

let planVersion = 0;
async function refreshPlan() {
  const version = ++planVersion;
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

function renderLaunchView() {
  const trainable = state.recipes.filter((r) => r.mode === "trainable");
  const spec = currentRecipe();
  const preset = spec?.presets.find((p) => p.id === state.selectedPresetId);
  const isCourse = preset?.kind === "course";
  const auth = state.auth || {};
  const selectedModel = state.catalog?.models.find(m => m.id === state.form.model_id);
  const modelAccess = (auth.model_access || []).find((m) => m.repo === selectedModel?.repo);
  const plan = state.plan;

  return `
    <div class="section-head">
      <div>
        <div class="eyebrow">Pre-Built Open-Source Training Runs</div>
        <h1>Choose a task and configure training</h1>
      </div>
      <div class="row-actions">
        <button class="secondary-btn" id="quick-smoke-btn">Run Free CPU Smoke</button>
      </div>
    </div>

    ${
      !auth.authenticated
        ? `<div class="banner">
            <div>
              <strong>Unlock cloud GPU training with your Hugging Face token</strong>
              <span>Explore presets, inspect datasets, and preview CLI commands offline. Connect a fine-grained HF_TOKEN once to unlock live quotes and 1-click job launches.</span>
            </div>
            <button class="primary-btn" id="banner-unlock-btn">Connect HF Token →</button>
          </div>`
        : ""
    }

    <div class="model-grid">
      ${trainable
        .map((m) => {
          const access = (auth.model_access || []).find((x) => x.key === m.key);
          const badge = m.gated
            ? access?.accessible
              ? `<span class="badge ok">gated · ok</span>`
              : `<span class="badge warn">gated</span>`
            : `<span class="badge">${esc(m.default_flavor)}</span>`;
          return `
            <button class="model-card ${m.key === state.selectedRecipe ? "selected" : ""}" data-recipe="${esc(m.key)}">
              <div class="model-card-top">
                <img class="model-logo" src="/assets/${esc(m.logo)}" alt="${esc(m.name)}" />
                ${badge}
              </div>
              <div>
                <div class="model-card-title">${esc(m.name)}</div>
                <div class="model-card-sub">${esc(m.domain)} · ${esc(m.task)}</div>
              </div>
            </button>
          `;
        })
        .join("")}
    </div>

    ${
      spec
        ? `<div class="two-col">
            <section class="panel">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap">
                <div>
                  <div class="eyebrow">${esc(spec.domain)} · metric: ${esc(spec.metric)}</div>
                  <h2>${esc(spec.name)}</h2>
                </div>
                <a class="mono" style="font-size:12px" href="https://huggingface.co/${esc(selectedModel?.repo || spec.repo)}" target="_blank" rel="noreferrer">${esc(selectedModel?.repo || spec.repo)} ↗</a>
              </div>
              <p>${esc(spec.note)}</p>

              ${
                modelAccess && !modelAccess.accessible && modelAccess.consent_url
                  ? `<div class="banner" style="margin:12px 0;padding:12px 14px">
                      <div>
                        <strong>Gated model terms required</strong>
                        <span>Accept access on Hugging Face before launching ${esc(spec.name)}.</span>
                      </div>
                      <a class="secondary-btn" href="${esc(modelAccess.consent_url)}" target="_blank" rel="noreferrer">Accept Terms ↗</a>
                    </div>`
                  : ""
              }

              <div class="eyebrow" style="margin-top:14px">Pre-Built Job Presets</div>
              <div class="preset-list">
                ${spec.presets
                  .map(
                    (p) => `
                    <button class="preset-card ${p.id === state.selectedPresetId ? "selected" : ""}" data-preset="${esc(p.id)}">
                      <strong>${esc(p.name)}</strong>
                      <small>${esc(p.summary)}</small>
                      <div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap">
                        <span class="badge">${esc(p.kind === "course" ? `units 0-${p.through}` : p.method)}</span>
                        <span class="badge">${esc(p.flavor)}</span>
                        <span class="badge">&le;$${p.budget_usd}</span>
                      </div>
                    </button>`
                  )
                  .join("")}
              </div>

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
                        <label for="f-model">Base model</label>
                        <select id="f-model">
                          ${state.catalog.models.map(m => `<option value="${esc(m.id)}" ${state.form.model_id === m.id ? "selected" : ""}>${esc(m.repo)}</option>`).join("")}
                        </select>
                      </div>
                      <div class="field">
                        <label for="f-method">Method</label>
                        <select id="f-method">
                          ${state.catalog.backends[state.form.backend].filter(v => state.catalog.models.find(m => m.id === state.form.model_id)?.methods.includes(v))
                            .map((v) => `<option value="${v}" ${state.form.method === v ? "selected" : ""}>${v.toUpperCase()}</option>`)
                            .join("")}
                        </select>
                      </div>
                      <div class="field">
                        <label for="f-backend">Worker Backend</label>
                        <select id="f-backend">
                          <option value="peft" ${state.form.backend === "peft" ? "selected" : ""}>PEFT (Auditable)</option>
                          <option value="trl" ${state.form.backend === "trl" ? "selected" : ""}>TRL (Batched SFT/DPO)</option>
                        </select>
                      </div>
                      <div class="field">
                        <label for="f-flavor">GPU Flavor</label>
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
                        <input id="f-budget" type="number" min="0.5" step="0.5" value="${esc(state.form.budget_usd)}" />
                      </div>
                    </div>

                    <div class="upload-zone">
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
                        <div>
                          <strong style="font-size:13px">Dataset: ${state.form.custom_filename ? esc(state.form.custom_filename) : `Bundled ${esc(spec.key)} starter kit`}</strong>
                          <div style="font-size:12px;color:var(--muted)">Optional: drop or choose a custom UTF-8 JSONL or CSV (id, split, prompt, target)</div>
                        </div>
                        <div class="row-actions">
                          <input type="file" id="custom-ds-file" accept=".jsonl,.csv" style="width:auto;font-size:12px" />
                          ${state.form.custom_filename ? `<button class="ghost-btn" id="clear-custom-ds">Reset</button>` : ""}
                        </div>
                      </div>
                    </div>`
              }
            </section>

            <aside class="panel">
              <div class="eyebrow">Plan &amp; Cost Admission</div>
              <h2>${isCourse ? "Multi-Step Course Controller" : "Single HF Job Summary"}</h2>

              ${
                state.planError
                  ? `<div class="badge err" style="display:block;padding:10px;border-radius:8px;margin:10px 0">${esc(state.planError)}</div>`
                  : plan
                  ? `
                    <div class="quote-box">
                      <div>
                        <div class="metric-val">${plan.quote.estimated_max_usd != null ? `$${Number(plan.quote.estimated_max_usd).toFixed(2)}` : "N/A"}</div>
                        <div class="metric-lbl">${plan.quote.live ? "Live Max Cost" : "Est. Max Cost"}</div>
                      </div>
                      <div>
                        <div class="metric-val">${plan.flavor}</div>
                        <div class="metric-lbl">${plan.minutes}m Timeout</div>
                      </div>
                      <div>
                        <div class="metric-val">${plan.train_rows}/${plan.eval_rows}</div>
                        <div class="metric-lbl">Train / Eval</div>
                      </div>
                    </div>

                    <p style="font-size:12px">${esc(plan.model_repo)} · ${esc(plan.quote.note)}</p>
                    ${plan.course_steps.length ? `<details><summary>Proposed step limits</summary>${plan.course_steps.map(step => `<p>${esc(step.name)} · ${esc(step.flavor)} · ${esc(step.timeout)} · $${esc(step.max_usd || "0")}</p>`).join("")}</details>` : ""}
                    ${(plan.warnings || []).map((w) => `<div class="badge warn" style="display:block;padding:8px 10px;border-radius:8px;margin-bottom:8px;white-space:normal">${esc(w)}</div>`).join("")}

                    <div class="divider"></div>
                    <div style="display:flex;justify-content:space-between;align-items:center">
                      <span class="eyebrow" style="margin:0">Mirrored CLI Command</span>
                      <button class="ghost-btn" id="copy-cli-btn" style="font-size:12px">Copy</button>
                    </div>
                    <pre id="cli-mirror-code">${esc(plan.paid_cli_command)}</pre>

                    <div class="divider"></div>
                    ${
                      !auth.authenticated
                        ? `<button class="primary-btn" style="width:100%" id="panel-unlock-btn">Connect HF Token to Launch →</button>`
                        : !plan.quote.live ? `<button disabled>Live pricing required</button>` : !plan.quote.within_budget
                        ? `<button class="primary-btn" style="width:100%" disabled>Raise Budget Above $${Number(plan.quote.estimated_max_usd).toFixed(2)} to Launch</button>`
                        : !state.launchConfirm
                        ? `<button class="primary-btn" style="width:100%" id="arm-launch-btn">Review &amp; Launch Paid HF Job →</button>`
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
                  : `<p>Computing plan...</p>`
              }
            </aside>
          </div>`
        : ""
    }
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
            <label for="data-recipe-sel">Starter Kit</label>
            <select id="data-recipe-sel">
              ${state.recipes.map((r) => `<option value="${esc(r.key)}" ${state.dataRecipe === r.key ? "selected" : ""}>${esc(r.name)} (${esc(r.key)})</option>`).join("")}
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

function bindLaunchEvents() {
  $("#banner-unlock-btn")?.addEventListener("click", openAuthModal);
  $("#panel-unlock-btn")?.addEventListener("click", openAuthModal);
  $("#quick-smoke-btn")?.addEventListener("click", () => {
    state.tab = "data";
    ensureSamples(state.dataRecipe);
  });

  document.querySelectorAll(".model-card").forEach((btn) => {
    btn.onclick = async () => {
      applyPreset(btn.dataset.recipe);
      await refreshPlan();
      render();
    };
  });

  document.querySelectorAll(".preset-card").forEach((btn) => {
    btn.onclick = async () => {
      applyPreset(state.selectedRecipe, btn.dataset.preset);
      await refreshPlan();
      render();
    };
  });

  const bindField = (id, key, num = false) => {
    const el = $(id);
    if (!el) return;
    el.onchange = async () => {
      state.form[key] = num ? Number(el.value) : el.value;
      if (key === "backend" || key === "model_id") {
        const model = state.catalog.models.find(m => m.id === state.form.model_id);
        const supported = state.catalog.backends[state.form.backend].filter(v => model.methods.includes(v));
        if (!supported.includes(state.form.method)) state.form.method = supported[0];
      }
      state.launchConfirm = false;
      await refreshPlan();
      render();
    };
  };
  bindField("#f-model", "model_id");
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
    state.form.custom_content = await file.text();
    state.form.custom_filename = file.name;
    await refreshPlan();
    render();
  });

  $("#clear-custom-ds")?.addEventListener("click", async () => {
    state.form.custom_content = null;
    state.form.custom_filename = null;
    await refreshPlan();
    render();
  });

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
  const mode = requested || localStorage.getItem("mt-mode") || "quick";
  localStorage.setItem("mt-mode", mode);
  if (mode === "quick") {
    document.body.classList.add("quick-mode");
    const {quick} = await import("./quick.js");
    return quick();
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
    if (recipes.length) {
      applyPreset(recipes[0].key);
      await refreshPlan();
    }
  } catch (err) {
    toast("Failed to connect to local API: " + err.message);
  }
  render();
}

init();
