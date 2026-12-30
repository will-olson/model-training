// Standalone Stanford view. All server-provided text is inserted as text, never HTML.
const element = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
};

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(`/api/v1/stanford/${path}`, options);
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(`Server returned an invalid response (${response.status}).`);
  }
  if (!response.ok) {
    const message = typeof data?.detail === "string" ? data.detail :
      typeof data?.error === "string" ? data.error : `Request failed (${response.status}).`;
    throw new Error(message);
  }
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    throw new Error("Server returned an invalid response.");
  }
  return data;
}

function sourceLink(url) {
  if (typeof url !== "string") return null;
  try {
    const parsed = new URL(url);
    if (!["http:", "https:"].includes(parsed.protocol)) return null;
    const link = element("a", "sf-source-link", "Open source");
    link.href = parsed.href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    return link;
  } catch {
    return null;
  }
}

const text = value => typeof value === "string" ? value : "";
const validCount = value => Number.isInteger(value) && value >= 0;

export async function stanford() {
  const root = document.getElementById("view-root");
  if (!root) throw new Error("Stanford view requires #view-root.");
  root.classList.remove("quick");
  root.classList.add("stanford-view");
  root.innerHTML = `
    <div class="sf-shell">
      <header class="sf-header">
        <p class="sf-eyebrow">Lecture workspace</p>
        <h1>Stanford mode</h1>
        <p>Explore lecture passages, prepare training, and review cards. Transcripts can contain errors or omissions.</p>
      </header>
      <section class="sf-overview" aria-labelledby="sf-readiness-title">
        <div class="sf-section-heading"><div><p class="sf-eyebrow">Workspace</p><h2 id="sf-readiness-title">Readiness</h2></div>
          <button type="button" class="sf-button sf-button-secondary" id="sf-refresh">Refresh status</button></div>
        <p id="sf-status-message" role="status" aria-live="polite">Checking readiness…</p>
        <div class="sf-readiness" id="sf-readiness"></div>
      </section>
      <div class="sf-tabs" role="tablist" aria-label="Stanford workspace">
        <button type="button" role="tab" id="sf-tab-ask" aria-controls="sf-panel-ask" aria-selected="true" tabindex="0">Ask</button>
        <button type="button" role="tab" id="sf-tab-train" aria-controls="sf-panel-train" aria-selected="false" tabindex="-1">Train</button>
        <button type="button" role="tab" id="sf-tab-review" aria-controls="sf-panel-review" aria-selected="false" tabindex="-1">Review</button>
      </div>
      <section class="sf-panel" id="sf-panel-ask" role="tabpanel" aria-labelledby="sf-tab-ask">
        <p class="sf-eyebrow">Find the source</p><h2>Search lectures</h2>
        <p>Search returns passages, not generated answers. Check the original lecture and its context.</p>
        <form id="sf-search-form">
          <label for="sf-query">Question or search terms</label>
          <div class="sf-search-row"><input id="sf-query" name="query" type="search" required autocomplete="off" placeholder="Search the lectures">
            <button type="submit" class="sf-button sf-button-primary" id="sf-search-submit">Search</button></div>
        </form>
        <p id="sf-search-message" role="status" aria-live="polite"></p>
        <div id="sf-results" class="sf-results"></div>
        <form id="sf-compare-form" class="sf-train-grid">
          <label for="sf-compare-prompt">Compare base and tuned answers for a finished adapter</label>
          <textarea id="sf-compare-prompt" rows="3" placeholder="Ask with the same lecture excerpt"></textarea>
          <label for="sf-compare-run">Finished run ID</label>
          <input id="sf-compare-run" type="text" autocomplete="off" placeholder="Optional run ID">
          <button type="submit" class="sf-button sf-button-secondary" id="sf-compare-submit">Compare answers</button>
        </form>
        <p id="sf-compare-message" role="status" aria-live="polite"></p>
        <div id="sf-compare-results" class="sf-results"></div>
      </section>
      <section class="sf-panel" id="sf-panel-train" role="tabpanel" aria-labelledby="sf-tab-train" hidden>
        <p class="sf-eyebrow">Training</p><h2>Train with care</h2>
        <p>Choose a lecture job and model, read the quote, then approve only if you want a paid run. Results stay AI-drafted until the locked cards are reviewed.</p>
        <div class="sf-train-grid">
          <label for="sf-token">Hugging Face token</label>
          <input id="sf-token" type="password" autocomplete="off" spellcheck="false" placeholder="hf_…">
          <button type="button" class="sf-button sf-button-secondary" id="sf-connect">Connect token</button>
          <label for="sf-model">Model</label>
          <select id="sf-model"></select>
          <label for="sf-job">Job</label>
          <select id="sf-job"></select>
          <label for="sf-init">Initialize from</label>
          <select id="sf-init">
            <option value="">Mistral base</option>
            <option value="will-olson/mt-clause-extract-461826afde">My clause-extraction adapter</option>
          </select>
          <p id="sf-corpus" role="status" aria-live="polite"></p>
          <p id="sf-plan" role="status" aria-live="polite">Choose a job to see the quote.</p>
          <button type="button" class="sf-button sf-button-primary" id="sf-train" disabled>Review paid run</button>
        </div>
        <p id="sf-train-message" role="status" aria-live="polite"></p>
        <div id="sf-train-results" class="sf-results"></div>
      </section>
      <section class="sf-panel" id="sf-panel-review" role="tabpanel" aria-labelledby="sf-tab-review" hidden>
        <div class="sf-section-heading"><div><p class="sf-eyebrow">Human review</p><h2>Review cards</h2></div>
          <button type="button" class="sf-button sf-button-secondary" id="sf-review-refresh">Reload cards</button></div>
        <p>Review the excerpt and fields against the source before deciding. Draft cards are not expert-validated.</p>
        <p id="sf-review-message" role="status" aria-live="polite"></p>
        <div class="sf-actions" id="sf-review-nav" hidden>
          <button type="button" class="sf-button sf-button-secondary" id="sf-review-prev">Previous card</button>
          <button type="button" class="sf-button sf-button-secondary" id="sf-review-next">Next card</button>
        </div>
        <div id="sf-review-cards" class="sf-results"></div>
      </section>
    </div>`;
  const shell = root.querySelector(".sf-shell");
  const $ = selector => shell.querySelector(selector);
  const active = () => shell.isConnected && root.contains(shell);
  const tabs = [...shell.querySelectorAll('[role="tab"]')];
  const reviewMessage = $("#sf-review-message");
  const reviewCards = $("#sf-review-cards");
  let reviewLoaded = false;
  let reviewItems = [];
  let reviewIndex = 0;
  let statusSerial = 0;
  let searchSerial = 0;
  let reviewSerial = 0;

  function showTab(tab, focus = false) {
    for (const item of tabs) {
      const selected = item === tab;
      item.setAttribute("aria-selected", String(selected));
      item.tabIndex = selected ? 0 : -1;
      shell.querySelector(`#${item.getAttribute("aria-controls")}`).hidden = !selected;
    }
    if (focus) tab.focus();
    if (tab.id === "sf-tab-review" && !reviewLoaded) loadReview();
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => showTab(tab));
    tab.addEventListener("keydown", event => {
      let next;
      if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
      else if (event.key === "ArrowLeft") next = (index + tabs.length - 1) % tabs.length;
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = tabs.length - 1;
      else return;
      event.preventDefault();
      showTab(tabs[next], true);
    });
  });

  async function loadStatus() {
    const serial = ++statusSerial;
    const target = $("#sf-readiness");
    const message = $("#sf-status-message");
    target.replaceChildren();
    message.textContent = "Checking readiness…";
    try {
      const data = await request("status");
      if (!active() || serial !== statusSerial) return;
      for (const [key, label] of [["sources", "Sources"], ["cards", "Review cards"],
        ["training_data", "Training data"], ["model", "Model"]]) {
        const info = data[key];
        const countRequired = key !== "model";
        const present = info && typeof info === "object" && info.ready === true &&
          (countRequired ? validCount(info.count) && info.count > 0 : Boolean(text(info.name).trim()));
        const card = element("div", "sf-readiness-card");
        card.append(element("span", "sf-readiness-label", label));
        card.append(element("strong", present ? "sf-ready" : "sf-not-ready", present ? "Ready" : "Not ready"));
        let detail = "Unavailable or incomplete";
        if (countRequired && validCount(info?.count)) detail = `${info.count} available`;
        if (key === "model" && text(info?.name).trim()) detail = info.name;
        if (typeof info?.detail === "string" && info.detail.trim()) detail += ` · ${info.detail}`;
        card.append(element("small", "", detail));
        target.append(card);
      }
      message.textContent = "Readiness reported by the local service. Review status does not establish expert validation.";
    } catch (error) {
      if (!active() || serial !== statusSerial) return;
      message.textContent = `Readiness unavailable: ${error.message} Sources, cards, training data and model are not ready until verified.`;
    }
  }
  $("#sf-refresh").addEventListener("click", loadStatus);

  $("#sf-search-form").addEventListener("submit", async event => {
    event.preventDefault();
    const query = $("#sf-query").value.trim();
    const message = $("#sf-search-message");
    const results = $("#sf-results");
    const submit = $("#sf-search-submit");
    if (!query) {
      message.textContent = "Enter a question or search terms.";
      return;
    }
    const serial = ++searchSerial;
    results.replaceChildren();
    message.textContent = "Searching lectures…";
    submit.disabled = true;
    try {
      const data = await request("search", { query });
      if (!active() || serial !== searchSerial) return;
      if (!Array.isArray(data.results)) throw new Error("Search results are missing.");
      const valid = data.results.filter(result => result && typeof result.excerpt === "string" &&
        result.excerpt.trim() && typeof result.course === "string" && result.course.trim() &&
        typeof result.lecture === "string" && result.lecture.trim());
      for (const result of valid) {
        const card = element("article", "sf-result");
        card.append(element("h3", "", `${result.course} · ${result.lecture}`));
        card.append(element("p", "sf-citation", text(result.title) || "Lecture transcript"));
        const quote = element("blockquote", "sf-quote", result.excerpt);
        card.append(quote);
        const link = sourceLink(result.url);
        if (link) card.append(link);
        results.append(card);
      }
      message.textContent = valid.length ?
        `${valid.length} cited passage${valid.length === 1 ? "" : "s"}${valid.length < data.results.length ? "; some incomplete results were omitted" : ""}.` :
        data.results.length ? "No complete cited passages returned. Sources may not be ready." :
          "No passages found. Sources may not be ready or the search may have no matches.";
    } catch (error) {
      if (!active() || serial !== searchSerial) return;
      message.textContent = `Search unavailable: ${error.message}`;
    } finally {
      if (active() && serial === searchSerial) submit.disabled = false;
    }
  });

  const fields = [
    ["true_claim", "True claim"], ["false_claim", "Incorrect claim"],
    ["question", "Question"], ["false_premise_question", "Question with false premise"],
    ["reference_answer", "Reference answer"], ["quote", "Exact supporting quote"],
    ["required_points", "Required points (one per line)"], ["corrections", "Transcript corrections"],
  ];
  function renderCard(card) {
    if (!card || typeof card.id !== "string" || !card.id.trim()) return null;
    const article = element("article", "sf-result sf-review-card");
    const heading = [text(card.course), text(card.lecture)].filter(Boolean).join(" · ") || "Unidentified lecture";
    article.append(element("h3", "", heading));
    article.append(element("p", "sf-citation", `Card ${card.id} · ${text(card.status) || "Status unavailable"}`));
    article.append(element("h4", "", "Excerpt"));
    article.append(element("blockquote", "sf-quote", text(card.excerpt) || "Not ready: excerpt not available."));
    const link = sourceLink(card.url);
    if (link) article.append(link);
    const form = element("form", "sf-card-form");
    const inputs = {};
    for (const [key, label] of fields) {
      const wrapper = element("label", "sf-field");
      wrapper.append(element("span", "", label));
      const input = element("textarea", "");
      input.rows = key === "reference_answer" || key === "corrections" ? 3 : 2;
      input.value = key === "required_points" && Array.isArray(card[key]) ?
        card[key].filter(point => typeof point === "string").join("\n") : text(card[key]);
      wrapper.append(input);
      form.append(wrapper);
      inputs[key] = input;
    }
    const actions = element("div", "sf-actions");
    const feedback = element("p", "sf-card-feedback");
    feedback.setAttribute("role", "status");
    feedback.setAttribute("aria-live", "polite");
    for (const [decision, label] of [["approve", "Approve"], ["edit", "Save edits"], ["reject", "Reject"]]) {
      const button = element("button", `sf-button ${decision === "approve" ? "sf-button-primary" : "sf-button-secondary"}`, label);
      button.type = "button";
      button.addEventListener("click", async () => {
        const changes = {};
        for (const [key] of fields) changes[key] = key === "required_points" ?
          inputs[key].value.split("\n").map(point => point.trim()).filter(Boolean) : inputs[key].value;
        if (decision === "approve") {
          const required = ["true_claim", "false_claim", "question", "false_premise_question", "reference_answer", "quote"];
          if (!text(card.course).trim() || !text(card.lecture).trim() || !text(card.excerpt).trim() ||
              required.some(key => !changes[key].trim()) || !changes.required_points.length) {
            feedback.textContent = "Not ready for approval: source, excerpt, and all review fields except corrections are required.";
            return;
          }
          if (!card.excerpt.includes(changes.quote)) {
            feedback.textContent = "Not ready for approval: the supporting quote must appear exactly in the excerpt.";
            return;
          }
        }
        const buttons = [...actions.querySelectorAll("button")];
        buttons.forEach(item => { item.disabled = true; });
        feedback.textContent = "Saving review…";
        try {
          const result = await request("review", { card_id: card.id, decision, card: changes });
          if (!active() || !article.isConnected) return;
          if (result.saved !== true) throw new Error("The server did not confirm that the review was saved.");
          feedback.textContent = `Review saved: ${label.toLowerCase()}.`;
          const state = article.querySelector(".sf-citation");
          state.textContent = `Card ${card.id} · ${text(result.status) || "Review saved"}`;
        } catch (error) {
          if (!active() || !article.isConnected) return;
          feedback.textContent = `Review not confirmed: ${error.message} Reload cards before retrying.`;
        } finally {
          if (active() && article.isConnected) buttons.forEach(item => { item.disabled = false; });
        }
      });
      actions.append(button);
    }
    form.append(actions, feedback);
    form.addEventListener("submit", event => event.preventDefault());
    article.append(form);
    return article;
  }
  function showReviewCard() {
    const nav = $("#sf-review-nav");
    reviewCards.replaceChildren();
    if (!reviewItems.length) {
      nav.hidden = true;
      reviewMessage.textContent = "No review cards available. Cards are not ready.";
      return;
    }
    reviewIndex = Math.max(0, Math.min(reviewIndex, reviewItems.length - 1));
    const node = renderCard(reviewItems[reviewIndex]);
    if (node) reviewCards.append(node);
    nav.hidden = reviewItems.length < 2;
    $("#sf-review-prev").disabled = reviewIndex === 0;
    $("#sf-review-next").disabled = reviewIndex >= reviewItems.length - 1;
    reviewMessage.textContent = `Card ${reviewIndex + 1} of ${reviewItems.length}. Approve, edit or reject after checking the excerpt.`;
  }
  async function loadReview() {
    const serial = ++reviewSerial;
    reviewLoaded = true;
    reviewCards.replaceChildren();
    $("#sf-review-nav").hidden = true;
    reviewMessage.textContent = "Loading review cards…";
    try {
      const data = await request("review");
      if (!active() || serial !== reviewSerial) return;
      if (!Array.isArray(data.cards)) throw new Error("Review cards are missing.");
      reviewItems = data.cards.filter(card => card && typeof card.id === "string" && card.id.trim());
      reviewIndex = 0;
      showReviewCard();
      if (reviewItems.length < data.cards.length && reviewItems.length) {
        reviewMessage.textContent += " Some incomplete cards were omitted.";
      }
    } catch (error) {
      if (!active() || serial !== reviewSerial) return;
      reviewLoaded = false;
      reviewItems = [];
      reviewMessage.textContent = `Review unavailable: ${error.message}`;
    }
  }
  $("#sf-review-refresh").addEventListener("click", loadReview);
  $("#sf-review-prev").addEventListener("click", () => { reviewIndex -= 1; showReviewCard(); });
  $("#sf-review-next").addEventListener("click", () => { reviewIndex += 1; showReviewCard(); });

  async function studio(path, body) {
    const response = await fetch(`/api/v1${path}`, body === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data?.detail || data?.error || `Request failed (${response.status}).`);
    return data;
  }

  $("#sf-compare-form").addEventListener("submit", async event => {
    event.preventDefault();
    const message = $("#sf-compare-message");
    const results = $("#sf-compare-results");
    results.replaceChildren();
    const prompt = $("#sf-compare-prompt").value.trim();
    const runId = $("#sf-compare-run").value.trim();
    if (!prompt || !runId) {
      message.textContent = "Enter a prompt with the lecture excerpt and a finished run ID.";
      return;
    }
    message.textContent = "Comparing base and tuned answers. This may be slow on this Mac.";
    try {
      const data = await request("compare", { prompt, run_id: runId });
      if (!active()) return;
      for (const [label, key] of [["Base", "baseline"], ["Tuned", "adapter"]]) {
        const card = element("article", "sf-result");
        card.append(element("h3", "", label));
        card.append(element("p", "", text(data[key]) || "No answer returned."));
        results.append(card);
      }
      message.textContent = "Side-by-side answers. Grounded scores do not judge tone or the full explanation.";
    } catch (error) {
      if (!active()) return;
      message.textContent = `Compare unavailable: ${error.message}`;
    }
  });

  let trainModels = [];
  let trainPlan = null;
  async function loadTrain() {
    const message = $("#sf-train-message");
    try {
      trainModels = await studio("/guided?collection=stanford");
      const modelSelect = $("#sf-model");
      modelSelect.replaceChildren(...trainModels.map(model => {
        const option = element("option", "", model.repo);
        option.value = model.id;
        return option;
      }));
      fillJobs();
      await loadCorpus();
    } catch (error) {
      message.textContent = `Training menu unavailable: ${error.message}`;
    }
  }
  async function loadCorpus() {
    const box = $("#sf-corpus");
    try {
      const status = await studio("/stanford/status");
      const cards = status.cards || {};
      const sources = status.sources || {};
      box.textContent = `Corpus: ${sources.detail || "unknown"} · Cards: ${cards.detail || "unknown"} · AI-drafted until 150 locked cards are reviewed · CC BY-NC-SA 4.0`;
    } catch (error) {
      box.textContent = `Corpus readiness unavailable: ${error.message}`;
    }
  }
  function fillJobs() {
    const model = trainModels.find(item => item.id === $("#sf-model").value) || trainModels[0];
    const jobSelect = $("#sf-job");
    jobSelect.replaceChildren(...(model?.jobs || []).map(job => {
      const option = element("option", "", job.name);
      option.value = job.id;
      return option;
    }));
    previewTrain();
  }
  async function previewTrain() {
    const planBox = $("#sf-plan");
    const button = $("#sf-train");
    trainPlan = null;
    button.disabled = true;
    const model = $("#sf-model").value;
    const job = $("#sf-job").value;
    if (!model || !job) {
      planBox.textContent = "No Stanford jobs are ready.";
      return;
    }
    planBox.textContent = "Checking plan…";
    try {
      const init = $("#sf-init").value;
      trainPlan = await studio("/jobs/plan", {
        model_id: model,
        preset_id: job,
        seed: 42,
        ...(init ? { init_adapter: init } : {}),
      });
      const quote = trainPlan.quote || {};
      const lineage = trainPlan.manifest?.init_adapter
        ? ` · warm start ${trainPlan.manifest.init_adapter.repo || trainPlan.manifest.init_adapter.run_id}`
        : "";
      planBox.textContent = `${trainPlan.model_repo} · ${trainPlan.flavor} · ${trainPlan.minutes} min · max $${quote.estimated_max_usd ?? "unavailable"} · ${trainPlan.train_rows} train / ${trainPlan.eval_rows} eval${lineage}. AI-drafted, not human-verified.`;
      button.disabled = false;
      button.textContent = "Review paid run";
      button.onclick = () => {
        button.textContent = `Confirm & train · $${quote.estimated_max_usd ?? "?"}`;
        button.onclick = launchTrain;
      };
    } catch (error) {
      planBox.textContent = `Plan unavailable: ${error.message}`;
    }
  }
  async function launchTrain() {
    const message = $("#sf-train-message");
    if (!trainPlan) return;
    message.textContent = "Submitting the approved job…";
    try {
      const run = await studio("/jobs/run", {
        model_id: $("#sf-model").value,
        preset_id: $("#sf-job").value,
        seed: 42,
        paid: true,
        plan_id: trainPlan.plan_id,
        idempotency_key: trainPlan.plan_id,
      });
      message.textContent = `Started ${run.run_id}. Track it in Full studio. No automatic second submission.`;
    } catch (error) {
      message.textContent = `Run not started: ${error.message}`;
    }
  }
  $("#sf-connect").addEventListener("click", async () => {
    const token = $("#sf-token").value;
    $("#sf-token").value = "";
    try {
      await studio("/auth/token?compact=true", { token, persist: "memory", verify: true });
      $("#sf-train-message").textContent = "Token kept in server memory.";
    } catch (error) {
      $("#sf-train-message").textContent = error.message;
    }
  });
  $("#sf-model").addEventListener("change", fillJobs);
  $("#sf-job").addEventListener("change", previewTrain);
  $("#sf-init").addEventListener("change", previewTrain);
  tabs.find(tab => tab.id === "sf-tab-train").addEventListener("click", loadTrain);

  await loadStatus();
}
