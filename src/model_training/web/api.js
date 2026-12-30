/**
 * Thin typed client for `/api/v1/*` localhost endpoints.
 */

async function request(path, options = {}) {
  const res = await fetch(`/api/v1${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    throw new Error(data?.detail || data?.error || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  guided: () => request("/guided"),
  evidence: id => request(`/jobs/${encodeURIComponent(id)}/evidence`),
  scoreExternal: (model, task, body) => request(`/guided/${encodeURIComponent(model)}/${encodeURIComponent(task)}/score`,
    {method: "POST", body: JSON.stringify(body)}),
  authStatus: (compact = false) => request("/auth/status?compact=" + compact),
  setToken: (token, persist = "memory", verify = true, compact = false) =>
    request("/auth/token?compact=" + compact, {
      method: "POST",
      body: JSON.stringify({ token, persist, verify }),
    }),
  clearToken: () => request("/auth/token", { method: "DELETE" }),

  catalog: () => request("/catalog"),
  finetuneCatalog: () => request("/finetune/catalog"),
  finetuneEvaluate: (task, model) => request(`/finetune/evaluate/${encodeURIComponent(task)}/${encodeURIComponent(model)}`),
  listRecipes: () => request("/recipes"),
  getSamples: (key, limit = 50) => request(`/recipes/${encodeURIComponent(key)}/samples?limit=${limit}`),

  validateData: (payload) =>
    request("/data/validate", { method: "POST", body: JSON.stringify(payload) }),

  planJob: (payload) =>
    request("/jobs/plan", { method: "POST", body: JSON.stringify(payload) }),
  runJob: (payload) =>
    request("/jobs/run", { method: "POST", body: JSON.stringify(payload) }),
  listJobs: (sync = false) => request(`/jobs?sync=${sync ? "true" : "false"}`),
  getJob: (runId, refresh = true) =>
    request(`/jobs/${encodeURIComponent(runId)}?refresh=${refresh ? "true" : "false"}`),
  getLogs: (runId, tail = 200) =>
    request(`/jobs/${encodeURIComponent(runId)}/logs?tail=${tail}`),
  cancelJob: (runId) =>
    request(`/jobs/${encodeURIComponent(runId)}/cancel`, { method: "POST" }),
  exportJob: (runId) =>
    request(`/jobs/${encodeURIComponent(runId)}/export`, { method: "POST" }),
  getReport: (runId) => request(`/jobs/${encodeURIComponent(runId)}/report`),

  exampleReport: () => request("/eval/example-report"),
  parseReport: (reportObj) =>
    request("/eval/parse-report", { method: "POST", body: JSON.stringify(reportObj) }),
  compareAdapter: (target, prompt) =>
    request("/eval/compare", { method: "POST", body: JSON.stringify({ target, prompt }) }),
  runSmoke: () => request("/smoke", { method: "POST" }),
};
