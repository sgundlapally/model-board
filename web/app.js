const JOBS = [
  {
    id: "hard",
    title: "Hardest work",
    blurb: "Deep reasoning, long projects, and the jobs where a wrong answer is expensive.",
    why: "Use a flagship when the task needs the strongest reasoning, even if it costs more.",
    ids: ["openai/gpt-6.3-astra", "anthropic/claude-fable-5-2", "google/gemini-4-carbon"],
  },
  {
    id: "code",
    title: "Coding and agents",
    blurb: "Write, debug, and run multi-step tool work without paying flagship prices every time.",
    why: "These models are positioned for coding, agents, or long-running tool use.",
    ids: ["anthropic/claude-opus-5-6", "openai/gpt-6.2-sol", "xai/grok-4.7", "google/gemini-4-neon"],
  },
  {
    id: "daily",
    title: "Everyday work",
    blurb: "Drafts, analysis, and product features that need a strong default.",
    why: "Balanced models are the usual starting point when you do not need the top of the range.",
    ids: ["anthropic/claude-sonnet-5-6", "openai/gpt-6.2-sol", "google/gemini-4-neon", "google/gemini-helium"],
  },
  {
    id: "cheap",
    title: "Cheap at volume",
    blurb: "Classification, extraction, routing, and anything you will call thousands of times.",
    why: "Start with the lowest official token prices. Move up only if quality fails.",
    ids: ["openai/gpt-6-luna", "anthropic/claude-haiku-5-5", "google/gemini-helium"],
  },
  {
    id: "vision",
    title: "Images, audio, video",
    blurb: "Work that is not just text: screenshots, documents, speech, or video.",
    why: "These cards list image, audio, or video input on the official model pages.",
    ids: ["google/gemini-4-carbon", "google/gemini-4-neon", "openai/gpt-6.3-astra", "xai/grok-4.7"],
  },
  {
    id: "write",
    title: "Writing and visual reasoning",
    blurb: "Clear writing, computer use, and tasks that mix text with what is on screen.",
    why: "Terra is the OpenAI model called out for visual reasoning, computer use, and writing.",
    ids: ["openai/gpt-6.1-terra", "anthropic/claude-sonnet-5-6", "google/gemini-helium"],
  },
];

const state = { models: [], company: "all", role: "all", job: null, picked: [] };

const money = (n) => n == null ? "unknown" : `$${Number(n).toFixed(2)}`;
const text = (v) => v == null || v === "" ? "unknown" : String(v);

function roleOf(m) {
  const price = m.input_price;
  if (price != null && price <= 0.5) return "budget";
  if (price != null && price >= 8) return "flagship";
  if (/flagship|hardest|demanding|strongest|complex software/i.test(m.best_for || "")) return "flagship";
  if (price != null && price <= 2) return "workhorse";
  return "balanced";
}

function roleLabel(role) {
  return { flagship: "Flagship", balanced: "Balanced", workhorse: "Workhorse", budget: "Budget" }[role] || role;
}

function pickWhen(m) {
  return m.best_for || "Use when the official page matches your job.";
}

function skipWhen(m) {
  const role = roleOf(m);
  if (role === "flagship") return "Skip for cheap, high-volume calls. You will pay flagship rates for simple work.";
  if (role === "budget") return "Skip when the task needs the strongest reasoning or the longest careful answer.";
  if (role === "workhorse") return "Skip if you already know you need a flagship, or if a cheaper model already passes your eval.";
  return "Skip if a cheaper model already does the job, or if the task is unusually hard.";
}

function priceShare(m) {
  const max = Math.max(...state.models.map((x) => x.output_price || 0), 1);
  return Math.max(6, Math.round(((m.output_price || 0) / max) * 100));
}

async function load() {
  const res = await fetch("/models.json", { cache: "no-store" });
  if (!res.ok) throw new Error("Catalog is not published yet.");
  const data = await res.json();
  state.models = (data.models || []).map((m) => ({ ...m, role: roleOf(m) }));
  const when = data.updated_at ? new Date(data.updated_at).toLocaleString() : "unknown";
  document.getElementById("updated").textContent = `${state.models.length} current models · updated ${when}`;
  renderJobs();
  renderFilters();
  renderCards();
  renderCompare();
  renderTray();
}

function renderJobs() {
  const grid = document.getElementById("job-grid");
  grid.replaceChildren(...JOBS.map((job) => {
    const btn = document.createElement("button");
    btn.className = "job" + (state.job === job.id ? " on" : "");
    btn.innerHTML = `<b>${job.title}</b><span>${job.blurb}</span>`;
    btn.onclick = () => chooseJob(job.id);
    return btn;
  }));
  const panel = document.getElementById("job-pick");
  const job = JOBS.find((j) => j.id === state.job);
  if (!job) {
    panel.hidden = true;
    return;
  }
  const models = job.ids.map((id) => state.models.find((m) => m.id === id)).filter(Boolean);
  panel.hidden = false;
  panel.innerHTML = `<h3>${job.title}</h3><p>${job.why}</p><div class="picks">${
    models.map((m) => `<div class="pick-card"><strong>${m.name}</strong><span class="muted">${m.company} · ${money(m.input_price)} in / ${money(m.output_price)} out</span><p>${pickWhen(m)}</p></div>`).join("")
  }</div>`;
}

function chooseJob(id) {
  state.job = state.job === id ? null : id;
  renderJobs();
  renderCards();
  document.getElementById("models").scrollIntoView({ behavior: "smooth", block: "start" });
}

function renderFilters() {
  const box = document.getElementById("filters");
  const companies = ["all", ...new Set(state.models.map((m) => m.company))];
  const roles = ["all", "flagship", "balanced", "workhorse", "budget"];
  box.replaceChildren(
    ...companies.map((name) => filterBtn(name === "all" ? "All companies" : name, state.company === name, () => {
      state.company = name; renderFilters(); renderCards();
    })),
    ...roles.map((role) => filterBtn(role === "all" ? "All roles" : roleLabel(role), state.role === role, () => {
      state.role = role; renderFilters(); renderCards();
    }, "role")),
  );
}

function filterBtn(label, on, click, extra = "") {
  const btn = document.createElement("button");
  btn.textContent = label;
  btn.className = `${extra} ${on ? "on" : ""}`.trim();
  btn.onclick = click;
  return btn;
}

function visible() {
  const job = JOBS.find((j) => j.id === state.job);
  return state.models.filter((m) => {
    if (state.company !== "all" && m.company !== state.company) return false;
    if (state.role !== "all" && m.role !== state.role) return false;
    if (job && !job.ids.includes(m.id)) return false;
    return true;
  });
}

function renderCards() {
  const box = document.getElementById("model-grid");
  const job = JOBS.find((j) => j.id === state.job);
  box.replaceChildren(...visible().map((m) => {
    const card = document.createElement("article");
    card.className = "card" + (job && job.ids.includes(m.id) ? " highlight" : "");
    card.innerHTML = `
      <div class="topline">
        <div class="company">${m.company} · ${m.family || ""}</div>
        <span class="badge ${m.role}">${roleLabel(m.role)}</span>
      </div>
      <h3>${m.name}</h3>
      <p class="why">${pickWhen(m)}</p>
      <p class="trade">${skipWhen(m)}</p>
      <div class="stats">
        <div><span>Context</span><b>${text(m.context)}</b></div>
        <div><span>Max output</span><b>${text(m.max_output)}</b></div>
        <div><span>Input / 1M</span><b>${money(m.input_price)}</b></div>
        <div><span>Output / 1M</span><b>${money(m.output_price)}</b></div>
      </div>
      <div class="bar" title="Output price compared with the most expensive model here"><i style="width:${priceShare(m)}%"></i></div>
      <div class="chips">${(m.modalities || []).map((x) => `<span class="chip">${x}</span>`).join("")}
        ${m.tools ? '<span class="chip">tools</span>' : ""}
        ${m.reasoning ? '<span class="chip">reasoning</span>' : ""}
      </div>
      <div class="muted">${m.api_id}</div>
      <a href="${m.source_url}" target="_blank" rel="noreferrer">Official source</a>
      <label class="pick"><input type="checkbox" data-id="${m.id}" ${state.picked.includes(m.id) ? "checked" : ""}> Add to compare</label>
    `;
    card.querySelector("input").onchange = (e) => toggle(m.id, e.target.checked);
    return card;
  }));
}

function toggle(id, on) {
  if (on && !state.picked.includes(id)) {
    if (state.picked.length >= 4) {
      renderCards();
      return;
    }
    state.picked.push(id);
  }
  if (!on) state.picked = state.picked.filter((x) => x !== id);
  renderCards();
  renderCompare();
  renderTray();
}

function renderTray() {
  const tray = document.getElementById("tray");
  tray.hidden = state.picked.length === 0;
  document.getElementById("tray-count").textContent = `${state.picked.length} selected`;
}

function renderCompare() {
  const box = document.getElementById("compare-table");
  const rows = state.picked.map((id) => state.models.find((m) => m.id === id)).filter(Boolean);
  if (!rows.length) {
    box.innerHTML = "<p class='muted'>Add models from the cards, or start with a job above.</p>";
    return;
  }
  const fields = [
    ["Use this when", (m) => pickWhen(m)],
    ["Skip this when", (m) => skipWhen(m)],
    ["Role", (m) => roleLabel(m.role)],
    ["Company", (m) => m.company],
    ["API id", (m) => m.api_id],
    ["Context", (m) => text(m.context)],
    ["Max output", (m) => text(m.max_output)],
    ["Input / 1M", (m) => money(m.input_price)],
    ["Output / 1M", (m) => money(m.output_price)],
    ["Inputs", (m) => (m.modalities || []).join(", ") || "unknown"],
    ["Tools", (m) => m.tools ? "yes" : "unknown"],
    ["Reasoning", (m) => m.reasoning ? "yes" : "unknown"],
  ];
  box.innerHTML = `<table><thead><tr><th></th>${rows.map((m) => `<th>${m.name}</th>`).join("")}</tr></thead><tbody>
    ${fields.map(([label, fn]) => `<tr><th>${label}</th>${rows.map((m) => `<td>${fn(m) || "unknown"}</td>`).join("")}</tr>`).join("")}
  </tbody></table>`;
}

load().catch((err) => {
  document.getElementById("updated").textContent = err.message;
});
