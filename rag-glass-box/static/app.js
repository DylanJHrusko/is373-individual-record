// RAG Glass Box — front end. Plain JavaScript, no libraries.
// The server streams pipeline events (Server-Sent Events); each handler below
// updates one panel the moment its stage finishes.

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const ui = {
  status: null,
  mode: "vector",
  backend: "gemini",
  strategy: "section",
  urls: {},
  titles: {},
  source: null,         // current EventSource
  t0: 0,                // when the current run started
  lastMapBackend: null,
  verifyStatus: {},     // citation id -> status
  answer: "",
};

// ------------------------------------------------------------------ helpers
async function api(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

function stream(path, onEvent, onEnd) {
  if (ui.source) ui.source.close();
  const es = new EventSource(path);
  ui.source = es;
  es.onmessage = (m) => {
    const ev = JSON.parse(m.data);
    if (ev.type === "end") { es.close(); ui.source = null; onEnd?.(); return; }
    onEvent(ev);
  };
  es.onerror = () => {
    es.close(); ui.source = null;
    log("error", "Connection to the local server closed.");
    onEnd?.();
  };
}

function docIndex(doc) { return (ui.status?.docs || []).findIndex((d) => d.id === doc); }
function docColor(doc) {
  const i = Math.max(0, docIndex(doc));
  const dark = matchMedia("(prefers-color-scheme: dark)").matches;
  return `hsl(${(i * 137.508 + 20) % 360} 68% ${dark ? 64 : 48}%)`;
}
function docTitle(doc) { return (ui.status?.docs || []).find((d) => d.id === doc)?.title || doc; }

function log(kind, text) {
  const li = document.createElement("li");
  li.className = kind;
  const t = ui.t0 ? `+${Math.round(performance.now() - ui.t0)}ms` : new Date().toLocaleTimeString();
  li.innerHTML = `<b>${t}</b>${esc(text)}`;
  li.title = text;
  const el = $("#log");
  el.appendChild(li);
  el.scrollTop = el.scrollHeight;
}

function explain(sel, html) { const el = $(sel); el.innerHTML = html; el.classList.add("live"); }

function segmented(id, key, onChange) {
  $$(`#${id} button`).forEach((b) => b.addEventListener("click", () => {
    $$(`#${id} button`).forEach((x) => x.classList.toggle("on", x === b));
    ui[key] = b.dataset.v;
    onChange?.(b.dataset.v);
  }));
}
function setSeg(id, value) { $$(`#${id} button`).forEach((x) => x.classList.toggle("on", x.dataset.v === value)); }

// ------------------------------------------------------------------ status / header
function renderStatus() {
  const s = ui.status;
  const live = s.has_key && s.gemini_ready;
  $("#pills").innerHTML = [
    `<span class="pill ${live ? "good" : "warn"}">${live ? "● Gemini live" : "● offline mode"}</span>`,
    `<span class="pill" title="embedding model">${esc(s.embed_model)} · ${s.embed_dim}d</span>`,
    `<span class="pill" title="chat model">${esc(s.chat_model)}</span>`,
    `<span class="pill" title="chunks in index">${s.chunk_count} chunks</span>`,
    s.graph_ready ? `<span class="pill" title="knowledge graph">${s.graph.nodes} entities · ${s.graph.edges} facts</span>` : `<span class="pill warn">no graph</span>`,
  ].join("");
  $("#graph-btn").disabled = !s.graph_ready;
  if (!s.graph_ready && ui.mode === "graph") { ui.mode = "vector"; setSeg("mode", "vector"); }
  renderGraphOverview();
  const sel = $("#corpus");
  sel.innerHTML = s.corpora.map((c) => `<option value="${c.id}" ${c.id === s.corpus ? "selected" : ""}>${esc(c.label)}</option>`).join("");
  $("#suggested").innerHTML = (s.suggested || []).map((q) => `<button type="button">${esc(q)}</button>`).join("");
  $$("#suggested button").forEach((b) => b.addEventListener("click", () => { $("#question").value = b.textContent; ask(); }));
  $("#legend").innerHTML = s.docs.map((d) => `<span><i style="background:${docColor(d.id)}"></i>${esc(d.id)}</span>`).join("");
  if (!s.gemini_ready) { ui.backend = "tfidf"; setSeg("backend", "tfidf"); }
  // keep chunk lab in sync with the built index
  ui.strategy = s.strategy; setSeg("strategy", s.strategy);
  $("#size").value = s.size; $("#size-out").value = s.size;
  $("#overlap").value = s.overlap; $("#overlap-out").value = s.overlap;
  $("#chunk-doc").innerHTML = s.docs.map((d) => `<option value="${d.id}">${esc(d.filename)}</option>`).join("");
  renderMap(ui.backend === "gemini" && s.gemini_ready ? "gemini" : "tfidf");
  $("#check-tag").textContent = `${(s.suggested || []).length} questions ready`;
}

// ------------------------------------------------------------------ embedding map
const MAP = { w: 640, h: 420, pad: 28 };
function renderMap(backend, query = null, neighbors = []) {
  const pts = ui.status?.map?.[backend];
  const svg = $("#map");
  ui.lastMapBackend = backend;
  if (!pts || !pts.length) { svg.innerHTML = ""; return; }
  $("#map-tag").textContent = backend === "gemini" ? `${ui.status.embed_model} → PCA 2D` : `TF-IDF ${ui.status.tfidf_dim}d → PCA 2D`;
  const xs = pts.map((p) => p.x), ys = pts.map((p) => p.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const sx = (x) => MAP.pad + ((x - x0) / ((x1 - x0) || 1)) * (MAP.w - 2 * MAP.pad);
  const sy = (y) => MAP.h - MAP.pad - ((y - y0) / ((y1 - y0) || 1)) * (MAP.h - 2 * MAP.pad);
  const near = new Set(neighbors);
  let html = "";
  if (query) {
    const qx = Math.min(Math.max(sx(query[0]), 12), MAP.w - 12);
    const qy = Math.min(Math.max(sy(query[1]), 12), MAP.h - 12);
    for (const p of pts) if (near.has(p.id)) html += `<line class="ray" x1="${qx}" y1="${qy}" x2="${sx(p.x)}" y2="${sy(p.y)}"/>`;
    html += pts.map(dot).join("");
    html += `<path class="query" d="M${qx} ${qy - 10} L${qx + 10} ${qy} L${qx} ${qy + 10} L${qx - 10} ${qy} Z"/>`;
    html += `<text class="qlabel" x="${qx + 14}" y="${qy + 4}">your question</text>`;
  } else {
    html = pts.map(dot).join("");
  }
  svg.innerHTML = html;
  svg.classList.toggle("focus", !!query);
  function dot(p) {
    return `<circle class="pt${near.has(p.id) ? " near" : ""}" data-id="${esc(p.id)}" data-doc="${esc(p.doc)}" cx="${sx(p.x).toFixed(1)}" cy="${sy(p.y).toFixed(1)}" r="${near.has(p.id) ? 7 : 4.5}" fill="${docColor(p.doc)}"/>`;
  }
}

function setupMapTips() {
  const svg = $("#map"), tip = $("#map-tip");
  svg.addEventListener("mousemove", (e) => {
    const c = e.target.closest("circle.pt");
    if (!c) { tip.hidden = true; return; }
    const box = svg.parentElement.getBoundingClientRect();
    tip.hidden = false;
    tip.innerHTML = `<b>${esc(c.dataset.id)}</b><br>${esc(docTitle(c.dataset.doc))}`;
    tip.style.left = `${Math.min(e.clientX - box.left + 12, box.width - 200)}px`;
    tip.style.top = `${e.clientY - box.top + 12}px`;
  });
  svg.addEventListener("mouseleave", () => { tip.hidden = true; });
  svg.addEventListener("click", (e) => { const c = e.target.closest("circle.pt"); if (c) flashChunk(c.dataset.id); });
}

function flashChunk(id) {
  $$(`[data-chunk="${CSS.escape(id)}"]`).forEach((el) => {
    el.classList.add("flash", "open");
    setTimeout(() => el.classList.remove("flash"), 1600);
  });
  $$(`#map circle[data-id="${CSS.escape(id)}"]`).forEach((c) => {
    c.classList.add("flash"); setTimeout(() => c.classList.remove("flash"), 1600);
  });
}

// ------------------------------------------------------------------ timeline
function step(id, state, ms) {
  const node = $(`.node[data-step="${id}"]`);
  if (!node) return;
  node.classList.remove("active", "done", "skipped", "failed");
  if (state) node.classList.add(state);
  if (ms !== undefined) node.querySelector("em").textContent = ms === null ? "" : `${ms} ms`;
}
function resetTimeline() { $$(".node").forEach((n) => { n.className = "node"; n.querySelector("em").textContent = ""; }); }

// ------------------------------------------------------------------ asking
function ask() {
  const q = $("#question").value.trim();
  if (!q || ui.source) return;
  const rag = $("#rag").checked;
  ui.t0 = performance.now();
  ui.answer = ""; ui.verifyStatus = {};
  resetTimeline();
  $("#log").innerHTML = "";
  ["keyword", "vector", "hybrid", "graph"].forEach((n) => { $(`#list-${n}`).innerHTML = ""; });
  $("#facts").innerHTML = "";
  $("#answer").className = "answer"; $("#answer").textContent = "";
  $("#verify").innerHTML = ""; $("#answer-meta").innerHTML = "";
  $("#prompt-system").textContent = ""; $("#prompt-user").textContent = "";
  $("#answer-tag").textContent = "working…";
  $("#ask-btn").disabled = true;
  step("question", "done", 0);
  step("embed", "active");
  log("step", `question: "${q}"`);

  const params = new URLSearchParams({ q, k: $("#k").value, mode: ui.mode, backend: ui.backend, rag: rag ? "1" : "0" });
  stream(`/api/ask?${params}`, handleAskEvent, () => {
    $("#ask-btn").disabled = false;
    $("#answer").classList.remove("streaming");
  });
}

function handleAskEvent(ev) {
  switch (ev.type) {
    case "start": break;
    case "warn": log("warn", ev.message); break;
    case "error": log("error", ev.message); $("#answer-tag").textContent = "error"; break;
    case "token":
      if (!ui.answer) { step("generate", "active"); log("step", "first token arrived"); }
      ui.answer += ev.text;
      $("#answer").classList.add("streaming");
      renderAnswer();
      break;
    case "step": onStep(ev); break;
    case "done":
      log("step", `done in ${ev.total_ms} ms`);
      $("#answer-tag").textContent = `${ev.total_ms} ms total`;
      break;
  }
}

function onStep(ev) {
  log("step", `${ev.id}${ev.ms !== undefined ? ` · ${ev.ms} ms` : ""}`);
  switch (ev.id) {
    case "embed": {
      step("embed", "done", ev.ms); step("retrieve", "active");
      renderFingerprint(ev);
      break;
    }
    case "retrieve": {
      step("retrieve", "done", ev.ms); step("prompt", "active");
      renderRetrieval(ev);
      break;
    }
    case "graph": {
      renderGraph(ev);
      break;
    }
    case "map": {
      renderMap(ev.backend, ev.query, ev.neighbors);
      explain("#map-explain", `The ◆ is where your question lands. Dashed lines point to the <b>${ev.neighbors.length} chunks sent to the model</b>. (The 2D map is an approximation. The real comparison happens in all ${ev.backend === "gemini" ? ui.status.embed_dim : ui.status.tfidf_dim} dimensions.)`);
      break;
    }
    case "prompt": {
      step("prompt", "done", ev.ms); step("generate", "active");
      $("#prompt-system").textContent = ev.system;
      $("#prompt-user").innerHTML = esc(ev.user).replace(/^\[([\w./-]+#\d+)\]/gm, '<span class="src">[$1]</span>');
      $("#prompt-tag").textContent = `≈${ev.est_tokens} tokens (estimate)`;
      break;
    }
    case "generate": {
      step("generate", ev.ok ? "done" : "failed", ev.ms);
      $("#answer").classList.remove("streaming");
      if (!ev.ok) { $("#answer").classList.add("empty"); $("#answer").textContent = "No answer (see the live event trace). Retrieval and the prompt above are still real."; }
      const u = ev.usage || {};
      if (u.promptTokenCount) $("#prompt-tag").textContent = `${u.promptTokenCount} input tokens (actual)`;
      $("#answer-meta").innerHTML = [
        `model ${esc(ev.model)}`,
        ev.first_token_ms != null ? `first token ${ev.first_token_ms} ms` : "",
        u.promptTokenCount ? `in ${u.promptTokenCount} tok` : "",
        u.candidatesTokenCount ? `out ${u.candidatesTokenCount} tok` : "",
        ev.replayed ? `<span class="banner warn">replayed from ${esc(ev.replayed)}</span>` : "",
      ].filter(Boolean).map((x) => `<span>${x}</span>`).join("");
      break;
    }
    case "verify": {
      step("verify", "done", 0);
      renderVerify(ev);
      break;
    }
  }
}

function renderFingerprint(ev) {
  const vals = ev.preview || [];
  const max = Math.max(...vals.map(Math.abs), 1e-9);
  $("#fingerprint").innerHTML = vals.map((v) => {
    const a = (Math.abs(v) / max).toFixed(2);
    const color = v === 0 ? "var(--soft)" : `rgba(var(${v > 0 ? "--pos" : "--neg"}), ${a})`;
    return `<i style="background:${color}" title="${v}"></i>`;
  }).join("");
  $("#fp-tag").textContent = `${ev.dim} numbers · ${ev.ms} ms`;
  if (ev.backend === "gemini") {
    explain("#fp-explain", `Gemini turned your question into <b>${ev.dim} numbers</b> in ${ev.ms} ms (first 96 shown). Almost every number is non-zero. Meaning is spread across all of them, and no single number means a human-readable "topic".`);
  } else {
    explain("#fp-explain", `Offline TF-IDF: <b>${ev.dim} dimensions, one per vocabulary word</b>, and only <b>${ev.nonzero}</b> are non-zero (the words in your question). That's why it can't match synonyms: "cost" and "fee" are different columns.`);
  }
}

function highlight(text, terms) {
  let html = esc(text);
  if (terms && terms.length) {
    const re = new RegExp(`\\b(${terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})\\b`, "gi");
    html = html.replace(re, "<mark>$1</mark>");
  }
  return html;
}

function renderRetrieval(ev) {
  const sent = new Set(ev.chosen);
  const onlyV = new Set(ev.only_vector), onlyK = new Set(ev.only_keyword);
  if (!ev.lists.graph) $("#list-graph").innerHTML = `<li class="empty">Knowledge graph not built (it needs Gemini).</li>`;
  for (const [name, cards] of Object.entries(ev.lists)) {
    const ol = $(`#list-${name}`);
    if (!cards.length) {
      ol.innerHTML = name === "graph"
        ? `<li class="empty">No connected facts. The question doesn't name any entity in the graph.</li>`
        : `<li class="empty">No matches. None of the question's words appear in any chunk.</li>`;
      continue;
    }
    const top = Math.max(...cards.map((c) => c.score), 1e-9);
    cards.forEach((c) => { if (c.url) { ui.urls[c.id] = c.url; ui.titles[c.id] = c.title; } });
    ol.innerHTML = cards.map((c, i) => {
      const isSent = sent.has(c.id) && name === ev.mode;
      const badge = name === "vector" && onlyV.has(c.id) ? `<span class="badge">only vector</span>`
        : name === "keyword" && onlyK.has(c.id) ? `<span class="badge">only keyword</span>` : "";
      return `<li data-chunk="${esc(c.id)}" class="${isSent ? "sent" : ""}" style="animation-delay:${i * 60}ms">
        <div class="row"><span class="dot" style="background:${docColor(c.doc)}"></span><span class="id">${esc(c.id)}</span>
        ${isSent ? `<span class="badge sent">→ model</span>` : ""}${badge}<span class="score">${c.score}</span></div>
        <div class="bar"><i style="width:${Math.max(4, (c.score / top) * 100)}%"></i></div>
        ${(c.facts || []).slice(0, 3).map((f) => `<div class="fact">↳ ${esc(f)}</div>`).join("")}
        <div class="text">${highlight(c.text, name === "keyword" || name === "hybrid" ? c.matched : [])}</div>
        ${c.url ? `<a class="src-link" href="${esc(c.url)}" target="_blank" rel="noopener">Official page: ${esc(c.title)} ↗</a>` : ""}</li>`;
    }).join("");
  }
  $$(".hits li[data-chunk]").forEach((li) => li.addEventListener("click", () => { li.classList.toggle("open"); flashChunk(li.dataset.chunk); }));
  const agree = ev.lists.vector.filter((c) => ev.lists.keyword.some((d) => d.id === c.id)).length;
  $("#ret-tag").textContent = `${ev.mode} → ${ev.chosen.length} chunks · ${ev.ms} ms`;
  let msg = `Vector and keyword search agreed on <b>${agree} of ${ev.k}</b> chunks.`;
  if (ev.only_vector.length) msg += ` Only vector found <b>${ev.only_vector.join(", ")}</b>, likely a match on meaning rather than exact words.`;
  if (ev.only_keyword.length) msg += ` Only keyword found <b>${ev.only_keyword.join(", ")}</b>, an exact word match.`;
  msg += ` Chunks marked <span class="badge sent">→ model</span> came from <b>${ev.mode}</b> search.`;
  explain("#ret-explain", msg);
}

function renderAnswer() {
  const html = esc(ui.answer).replace(/\[([^\[\]]+)\]/g, (whole, inner) => {
    const ids = inner.split(/[,;]\s*/).map((s) => s.trim());
    if (!ids.every((id) => /^[\w./-]+#\d+$/.test(id))) return whole;
    return ids.map((id) => `<span class="cite ${ui.verifyStatus[id] || ""}" data-id="${id}">${id}</span>`).join(" ");
  });
  $("#answer").innerHTML = html;
  $$("#answer .cite").forEach((c) => c.addEventListener("click", () => {
    flashChunk(c.dataset.id);
    $(".faceoff").scrollIntoView({ behavior: "smooth", block: "center" });
  }));
}

function renderVerify(ev) {
  ev.cited.forEach((c) => { ui.verifyStatus[c.id] = c.status; });
  if (ui.answer) renderAnswer();
  const out = [];
  if (!ev.rag) {
    out.push(`<div class="banner warn">RAG is off. The model answered from its training data alone. There are no sources, so nothing can be verified. Compare this answer with the RAG-on answer.</div>`);
  } else if (ev.abstained) {
    out.push(`<div class="banner good">The model said it didn't know. That's correct behavior when the retrieved sources don't contain the answer.</div>`);
  } else if (ev.uncited) {
    out.push(`<div class="banner bad">The answer has no citations, so you can't check where its claims came from.</div>`);
  }
  const good = ev.cited.filter((c) => c.status === "retrieved");
  const bad = ev.cited.filter((c) => c.status !== "retrieved");
  if (good.length) out.push(`<div class="banner good">✓ ${good.length} citation${good.length > 1 ? "s" : ""} point to chunks that were actually sent to the model.</div>`);
  const pages = [...new Map(good.filter((c) => ui.urls[c.id]).map((c) => [ui.urls[c.id], ui.titles[c.id]])).entries()];
  if (pages.length) out.push(`<div class="sources">Read the sources: ${pages.map(([url, title]) => `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(title)} ↗</a>`).join(" · ")}</div>`);
  if (bad.length) out.push(`<div class="banner bad">✗ ${bad.map((c) => `${esc(c.id)} (${c.status === "invented" ? "doesn't exist" : "exists but wasn't sent to the model"})`).join(", ")}</div>`);
  $("#verify").innerHTML = out.join("");
  if (ev.rag && good.length) explain("#answer-explain", "Green citations were checked: the model only saw those chunks, so it could have read the claim there. You should still read the chunk to confirm it actually supports the sentence.");
}

// ------------------------------------------------------------------ knowledge graph
function renderGraphOverview() {
  const g = ui.status?.graph;
  const svg = $("#graph");
  if (!ui.status?.graph_ready) {
    svg.innerHTML = `<text class="empty" x="360" y="200" text-anchor="middle">No knowledge graph yet. It's built with Gemini when a key is set.</text>`;
    $("#graph-tag").textContent = "not built";
    return;
  }
  $("#graph-tag").textContent = `${g.nodes} entities · ${g.edges} facts`;
  svg.innerHTML = `<text class="empty" x="360" y="190" text-anchor="middle">Ask a question to see the part of the graph it reaches.</text>
    <text class="empty" x="360" y="214" text-anchor="middle">Most connected: ${esc(g.top.slice(0, 5).map((t) => t.name).join(" · "))}</text>`;
  $("#facts").innerHTML = "";
}

function renderGraph(ev) {
  const svg = $("#graph");
  const W = 720, H = 400, cx = W / 2, cy = H / 2;
  if (!ev.nodes.length) {
    svg.innerHTML = `<text class="empty" x="${cx}" y="${cy}" text-anchor="middle">No entity from the question was found in the graph.</text>`;
  } else {
    const byHop = [[], [], []];
    ev.nodes.forEach((n) => byHop[Math.min(n.hop, 2)].push(n));
    const pos = {};
    const ring = [[0, 0], [190, 105], [320, 168]];
    byHop.forEach((list, hop) => list.forEach((n, i) => {
      if (hop === 0 && list.length === 1) { pos[n.id] = [cx, cy]; return; }
      const [rx, ry] = hop === 0 ? [130, 60] : ring[hop];
      const a = (i / list.length) * 2 * Math.PI + hop * 0.6 - Math.PI / 2;
      pos[n.id] = [Math.min(Math.max(cx + rx * Math.cos(a), 70), W - 70), Math.min(Math.max(cy + ry * Math.sin(a), 22), H - 22)];
    }));
    const sent = new Set(ev.used ? ev.sent : []);
    let html = "";
    for (const f of ev.facts) {
      const [a, b] = [pos[f.source], pos[f.target]];
      if (!a || !b) continue;
      const hot = sent.has(f.chunk) ? " hot" : "";
      html += `<line class="${hot}" x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}"/>`;
      html += `<text class="rel${hot}" x="${(a[0] + b[0]) / 2}" y="${(a[1] + b[1]) / 2 - 3}" text-anchor="middle">${esc(f.relation.slice(0, 26))}</text>`;
    }
    for (const n of ev.nodes) {
      const [x, y] = pos[n.id];
      html += `<circle class="h${Math.min(n.hop, 2)}" cx="${x}" cy="${y}" r="${n.seed ? 11 : 7}"><title>${esc(n.name)} (${n.degree} connections)</title></circle>`;
      html += `<text class="name" x="${x}" y="${y + (n.seed ? 26 : 20)}" text-anchor="middle">${esc(n.name.slice(0, 28))}</text>`;
    }
    svg.innerHTML = html;
  }
  const sent = new Set(ev.used ? ev.sent : []);
  $("#facts").innerHTML = ev.facts.length
    ? ev.facts.map((f) => `<li class="${sent.has(f.chunk) ? "hot" : ""}" data-chunk="${esc(f.chunk)}">${esc(f.text)} <code>[${esc(f.chunk)}]</code></li>`).join("")
    : `<li>No connected facts found.</li>`;
  $$("#facts li[data-chunk]").forEach((li) => li.addEventListener("click", () => flashChunk(li.dataset.chunk)));
  $("#graph-tag").textContent = `${ev.nodes.length} entities · ${ev.facts.length} facts · ${ev.ms} ms`;
  const seeds = ev.seeds.length ? ev.seeds.map((x) => `<b>${esc(x)}</b>`).join(", ") : "none";
  explain("#graph-explain", `Started from: ${seeds} (${esc(ev.seeded_from)}). The darkest dot is where the walk began, and lighter dots are 1–2 relationships away. ${ev.used ? "Highlighted lines are the facts whose chunks were <b>sent to the model</b>." : "Graph isn't the selected method, so these facts were <b>not</b> sent. Pick <b>Graph</b> to use them."}`);
}

// ------------------------------------------------------------------ chunking lab
let previewTimer = null;
let lastPreview = null;
function schedulePreview() { clearTimeout(previewTimer); previewTimer = setTimeout(loadPreview, 180); }
async function loadPreview() {
  const params = new URLSearchParams({ corpus: $("#corpus").value || ui.status.corpus, strategy: ui.strategy, size: $("#size").value, overlap: $("#overlap").value });
  lastPreview = await api(`/api/preview?${params}`);
  const p = lastPreview;
  const changed = !(ui.strategy === ui.status.strategy && +$("#size").value === ui.status.size && +$("#overlap").value === ui.status.overlap);
  $("#chunk-stats").innerHTML = [
    `<span><b>${p.count}</b> chunks</span>`,
    `<span>avg <b>${p.avg_words}</b> words</span>`,
    `<span>range <b>${p.min_words}–${p.max_words}</b></span>`,
    p.missing_embeddings != null ? `<span><b>${p.missing_embeddings}</b> new Gemini embeddings needed</span>` : `<span>offline: no embeddings needed</span>`,
    changed ? `<span class="badge">preview differs from the live index. Press Apply.</span>` : `<span>matches the live index</span>`,
  ].join("");
  $("#chunk-tag").textContent = `${ui.strategy} · ${$("#size").value} words · overlap ${$("#overlap").value}`;
  renderChunks();
}
function renderChunks() {
  if (!lastPreview) return;
  const doc = $("#chunk-doc").value;
  const color = docColor(doc);
  $("#chunks").innerHTML = lastPreview.chunks.filter((c) => c.doc_id === doc).map((c) => {
    let body = esc(c.text);
    if (c.overlap_words) {
      const cut = c.text.indexOf(" … ");
      body = `<span class="ov" title="copied from the previous chunk (overlap)">${esc(c.text.slice(0, cut))}</span> … ${esc(c.text.slice(cut + 3))}`;
    }
    return `<article class="chunk" style="--c:${color}"><header><span>${esc(c.id)}</span><span>${c.words} words</span></header><p>${body}</p></article>`;
  }).join("");
}
function rebuild(corpus) {
  if (ui.source) return;
  ui.t0 = 0;
  $("#apply").disabled = true; $("#ask-btn").disabled = true;
  const params = ui.public   // hosted: switching doc sets always uses the default (cached) chunking
    ? new URLSearchParams({ corpus, strategy: "section", size: 200, overlap: 0 })
    : new URLSearchParams({ corpus, strategy: ui.strategy, size: $("#size").value, overlap: $("#overlap").value });
  log("step", `rebuilding index: ${params}`);
  stream(`/api/index?${params}`, (ev) => {
    if (ev.type === "ready") {
      ui.status = ev.status; renderStatus(); loadPreview();
      resetTimeline();
      log("step", `index ready: ${ev.status.chunk_count} chunks`);
    } else if (ev.message) log(ev.type, ev.message);
  }, () => { $("#apply").disabled = !!ui.public; $("#ask-btn").disabled = false; });
}

// ------------------------------------------------------------------ check mode
function runCheck() {
  if (ui.source) return;
  const tbody = $("#check-table tbody");
  tbody.innerHTML = ""; $("#check-table").hidden = false;
  $("#run-check").disabled = true; $("#ask-btn").disabled = true;
  ui.t0 = performance.now();
  $("#check-tag").textContent = "running…";
  const params = new URLSearchParams({ k: $("#k").value, mode: ui.mode, backend: ui.backend });
  stream(`/api/check?${params}`, (ev) => {
    if (ev.type === "check_row") {
      const r = ev.row;
      const cls = r.verdict.startsWith("pass") ? "pass" : r.verdict.startsWith("fail") ? "fail" : "warn";
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${r.n}</td><td>${esc(r.question)}<div class="ans">${esc((r.answer || "").slice(0, 220))}${(r.answer || "").length > 220 ? "…" : ""}</div></td>
        <td>${esc(r.kind)}</td><td><code>${r.expect_abstain ? "abstain" : esc(r.expected.join(", "))}</code></td>
        <td><code>${esc((r.retrieved || []).join(", "))}</code></td><td><span class="verdict ${cls}">${esc(r.verdict)}</span></td>`;
      tbody.appendChild(tr);
      log("step", `check ${r.n}: ${r.verdict}`);
    } else if (ev.type === "check_done") {
      $("#check-tag").textContent = `${ev.passed}/${ev.total} passed`;
    } else if (ev.message) log(ev.type, ev.message);
  }, () => { $("#run-check").disabled = false; $("#ask-btn").disabled = false; });
}

// ------------------------------------------------------------------ wire up
async function init() {
  segmented("mode", "mode", (v) => {
    if (v === "graph" && !ui.status.graph_ready) { log("warn", "Knowledge graph isn't built (needs Gemini)."); ui.mode = "vector"; setSeg("mode", "vector"); }
  });
  segmented("backend", "backend", (v) => {
    if (v === "gemini" && !ui.status.gemini_ready) { log("warn", "Gemini vectors aren't available (no key or API error). Staying on TF-IDF."); ui.backend = "tfidf"; setSeg("backend", "tfidf"); }
    renderMap(ui.backend);
  });
  segmented("strategy", "strategy", schedulePreview);
  $("#k").addEventListener("input", () => { $("#k-out").value = $("#k").value; });
  $("#size").addEventListener("input", () => { $("#size-out").value = $("#size").value; schedulePreview(); });
  $("#overlap").addEventListener("input", () => { $("#overlap-out").value = $("#overlap").value; schedulePreview(); });
  $("#chunk-doc").addEventListener("change", renderChunks);
  $("#apply").addEventListener("click", () => rebuild(ui.status.corpus));
  $("#corpus").addEventListener("change", (e) => rebuild(e.target.value));
  $("#ask-form").addEventListener("submit", (e) => { e.preventDefault(); ask(); });
  $("#run-check").addEventListener("click", runCheck);
  setupMapTips();
  ui.status = await api("/api/status");
  // On a fresh server the first import runs in the background; wait for it instead of breaking.
  while (ui.status.chunk_count == null) {
    log("progress", "The server is still building its index (first start can take a few minutes)…");
    await new Promise((r) => setTimeout(r, 5000));
    ui.status = await api("/api/status");
  }
  if (ui.status.public) {
    // Hosted demo: re-chunking would spend embedding quota and change the index for everyone.
    ui.public = true;
    $("#apply").disabled = true;
    $("#apply").title = "Turned off on the hosted demo. Run the app locally to rebuild with other chunk sizes.";
    $("#apply").textContent = "Rebuild (local only)";
  }
  renderStatus();
  loadPreview();
  log("step", `ready: ${ui.status.corpus_label}, ${ui.status.chunk_count} chunks`);
}
init().catch((e) => log("error", e.message));
