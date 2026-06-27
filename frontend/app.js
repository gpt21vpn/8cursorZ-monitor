const API = "";

let activeTab = "text";
let selectedFiles = [];

const tabs = document.querySelectorAll(".tab");
const tabContents = document.querySelectorAll(".tab-content");
const textInput = document.getElementById("textInput");
const urlInput = document.getElementById("urlInput");
const fileInput = document.getElementById("fileInput");
const dropZone = document.getElementById("dropZone");
const preview = document.getElementById("preview");
const analyzeBtn = document.getElementById("analyzeBtn");
const btnLabel = document.getElementById("btnLabel");
const btnSpinner = document.getElementById("btnSpinner");
const results = document.getElementById("results");
const errorBox = document.getElementById("errorBox");
const historyToggle = document.getElementById("historyToggle");
const historyPanel = document.getElementById("historyPanel");
const closeHistory = document.getElementById("closeHistory");
const clearHistory = document.getElementById("clearHistory");
const historyList = document.getElementById("historyList");

// --- Досье ---
let dossierFiles = [];
const dossierName = document.getElementById("dossierName");
const dossierText = document.getElementById("dossierText");
const dossierUrl = document.getElementById("dossierUrl");
const dossierDrop = document.getElementById("dossierDrop");
const dossierFileInput = document.getElementById("dossierFileInput");
const dossierPreview = document.getElementById("dossierPreview");

dossierDrop.addEventListener("click", () => dossierFileInput.click());
dossierDrop.addEventListener("dragover", (e) => {
  e.preventDefault();
  dossierDrop.classList.add("drop-zone--dragover");
});
dossierDrop.addEventListener("dragleave", () => {
  dossierDrop.classList.remove("drop-zone--dragover");
});
dossierDrop.addEventListener("drop", (e) => {
  e.preventDefault();
  dossierDrop.classList.remove("drop-zone--dragover");
  const files = [...e.dataTransfer.files].filter((f) => f.type.startsWith("image/"));
  if (files.length) setDossierFiles(files);
});
dossierFileInput.addEventListener("change", () => {
  if (dossierFileInput.files.length) setDossierFiles([...dossierFileInput.files]);
});

function setDossierFiles(files) {
  dossierFiles = files;
  dossierPreview.innerHTML = files
    .map((f) => `<figure class="preview__item"><img src="${URL.createObjectURL(f)}" alt="preview"><figcaption>${escapeHtml(f.name)}</figcaption></figure>`)
    .join("");
  dossierPreview.classList.remove("hidden");
}

// --- Документы досье (PDF/DOCX/TXT) ---
let dossierDocs = [];
const dossierDocsDrop = document.getElementById("dossierDocsDrop");
const dossierDocsInput = document.getElementById("dossierDocsInput");
const dossierDocsListEl = document.getElementById("dossierDocsList");

dossierDocsDrop.addEventListener("click", () => dossierDocsInput.click());
dossierDocsDrop.addEventListener("dragover", (e) => { e.preventDefault(); dossierDocsDrop.classList.add("drop-zone--dragover"); });
dossierDocsDrop.addEventListener("dragleave", () => dossierDocsDrop.classList.remove("drop-zone--dragover"));
dossierDocsDrop.addEventListener("drop", (e) => {
  e.preventDefault();
  dossierDocsDrop.classList.remove("drop-zone--dragover");
  if (e.dataTransfer.files.length) setDossierDocs([...e.dataTransfer.files]);
});
dossierDocsInput.addEventListener("change", () => {
  if (dossierDocsInput.files.length) setDossierDocs([...dossierDocsInput.files]);
});

function setDossierDocs(files) {
  dossierDocs = files;
  dossierDocsListEl.innerHTML = files
    .map((f) => `<div class="docs-list__item">📄 ${escapeHtml(f.name)}</div>`)
    .join("");
  dossierDocsListEl.classList.remove("hidden");
}

// --- Арена (A/B) ---
let arenaFilesA = [];
let arenaFilesB = [];

function setupArenaSide(side) {
  const drop = document.getElementById("arenaDrop" + side);
  const input = document.getElementById("arenaFile" + side);
  const prev = document.getElementById("arenaPreview" + side);
  drop.addEventListener("click", () => input.click());
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("drop-zone--dragover"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("drop-zone--dragover"));
  drop.addEventListener("drop", (e) => {
    e.preventDefault();
    drop.classList.remove("drop-zone--dragover");
    const fs = [...e.dataTransfer.files].filter((x) => x.type.startsWith("image/"));
    if (fs.length) setArenaFiles(side, fs, prev);
  });
  input.addEventListener("change", () => {
    if (input.files.length) setArenaFiles(side, [...input.files], prev);
  });
}

function setArenaFiles(side, files, prev) {
  const capped = files.slice(0, 5);
  if (side === "A") arenaFilesA = capped; else arenaFilesB = capped;
  prev.innerHTML = capped
    .map((f) => `<figure class="preview__item"><img src="${URL.createObjectURL(f)}" alt="preview"><figcaption>${escapeHtml(f.name)}</figcaption></figure>`)
    .join("");
  prev.classList.remove("hidden");
}

setupArenaSide("A");
setupArenaSide("B");

tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    activeTab = tab.dataset.tab;
    tabs.forEach((t) => t.classList.toggle("tab--active", t === tab));
    tabContents.forEach((c) =>
      c.classList.toggle("tab-content--active", c.id === `tab-${activeTab}`)
    );
  });
});

dropZone.addEventListener("click", () => fileInput.click());

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("drop-zone--dragover");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drop-zone--dragover");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drop-zone--dragover");
  const files = [...e.dataTransfer.files].filter((f) => f.type.startsWith("image/"));
  if (files.length) setFiles(files);
});

fileInput.addEventListener("change", () => {
  if (fileInput.files.length) setFiles([...fileInput.files]);
});

function setFiles(files) {
  selectedFiles = files;
  preview.innerHTML = files
    .map((f) => `<figure class="preview__item"><img src="${URL.createObjectURL(f)}" alt="preview"><figcaption>${escapeHtml(f.name)}</figcaption></figure>`)
    .join("");
  preview.classList.remove("hidden");
}

function setLoading(loading) {
  analyzeBtn.disabled = loading;
  btnLabel.textContent = loading ? "Анализируем…" : "Проанализировать";
  btnSpinner.classList.toggle("hidden", !loading);
}

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
}

function hideError() {
  errorBox.classList.add("hidden");
}

function card(title, content) {
  if (Array.isArray(content)) {
    const items = content.map((i) => `<li>${escapeHtml(i)}</li>`).join("");
    return `<div class="card"><div class="card__title">${escapeHtml(title)}</div><ul class="card__list">${items}</ul></div>`;
  }
  return `<div class="card"><div class="card__title">${escapeHtml(title)}</div><div class="card__text">${escapeHtml(content)}</div></div>`;
}

function val(id) { const el = document.getElementById(id); return el ? el.value.trim() : ""; }
function arenaTextA() { return val("arenaTextA"); }
function arenaUrlA() { return val("arenaUrlA"); }
function arenaTextB() { return val("arenaTextB"); }
function arenaUrlB() { return val("arenaUrlB"); }

function escapeHtml(str) {
  const d = document.createElement("div");
  d.textContent = str;
  return d.innerHTML;
}

function renderTextAnalysis(data) {
  return [
    card("Резюме", data.summary),
    card("Сильные стороны", data.strengths),
    card("Слабые стороны", data.weaknesses),
    card("Уникальные офферы", data.unique_offers),
    card("Рекомендации", data.recommendations),
  ].join("");
}

function renderImageResults(items) {
  if (!items || !items.length) return '<p class="placeholder">Нет результатов</p>';
  return items
    .map((it) => {
      const head = items.length > 1
        ? `<h3 class="result-file">🖼 ${escapeHtml(it.filename || "image")}</h3>`
        : "";
      if (!it.success) {
        return head + `<div class="error-box">${escapeHtml(it.error || "Ошибка анализа")}</div>`;
      }
      return head + renderImageAnalysis(it.data);
    })
    .join("");
}

function renderImageAnalysis(data) {
  const score = Math.min(10, Math.max(0, data.visual_style_score));
  return [
    `<div class="card card--score">
      <div class="score-ring" style="--score: ${score}">
        <span>${score}</span>
      </div>
      <div>
        <div class="card__title">Визуальный стиль</div>
        <div class="card__text">${escapeHtml(data.visual_style_analysis)}</div>
      </div>
    </div>`,
    card("Описание", data.description),
    card("Маркетинговые инсайты", data.marketing_insights),
    card("Рекомендации", data.recommendations),
  ].join("");
}

function renderArenaSide(name, side, cls) {
  return `<div class="arena-res ${cls}">
    <div class="arena-res__head">
      <span class="arena-res__name">${escapeHtml(name)}</span>
      <span class="arena-res__score">${side.score}/10</span>
    </div>
    ${card("Плюсы", side.pros || [])}
    ${card("Минусы", side.cons || [])}
  </div>`;
}

function renderArena(json) {
  const d = json.data || {};
  let html = `<h3 class="result-file">⚔️ ${escapeHtml(json.name_a)} vs ${escapeHtml(json.name_b)}</h3>`;
  html += `<div class="arena-result-grid">
    ${renderArenaSide(json.name_a, d.company_a || {}, "arena-res--a")}
    ${renderArenaSide(json.name_b, d.company_b || {}, "arena-res--b")}
  </div>`;

  if (d.criteria && d.criteria.length) {
    const rows = d.criteria.map((c) => {
      const wa = c.winner === "a" ? "win" : "";
      const wb = c.winner === "b" ? "win" : "";
      return `<div class="crit-row">
        <div class="crit-name">${escapeHtml(c.name)}</div>
        <div class="crit-cell ${wa}">${escapeHtml(c.a)}</div>
        <div class="crit-cell ${wb}">${escapeHtml(c.b)}</div>
      </div>`;
    }).join("");
    html += `<div class="crit-table">
      <div class="crit-row crit-row--head"><div class="crit-name">Критерий</div><div class="crit-cell">А</div><div class="crit-cell">Б</div></div>
      ${rows}
    </div>`;
  }

  html += `<div class="verdict-box"><div class="verdict-box__title">⚖️ Вердикт ИИ</div><div>${escapeHtml(d.verdict || "")}</div></div>`;
  return html;
}

function renderDossier(json) {
  const d = json.dossier || {};

  const overallBadge =
    d.overall_score != null
      ? `<div class="card card--score">
           <div class="score-ring" style="--score: ${d.overall_score}"><span>${d.overall_score}</span></div>
           <div><div class="card__title">Оценка компании</div><div class="card__text">Общий балл по всем источникам: сайт, файлы, портфолио, позиционирование</div></div>
         </div>`
      : "";

  const visualNote =
    json.overall_visual_score != null
      ? `<div class="card"><div class="card__title">Визуал макетов: ${json.overall_visual_score}/10</div><div class="card__text">Средняя оценка только дизайна загруженных скриншотов/макетов (под-метрика, не общий балл)</div></div>`
      : "";

  let html = `<h3 class="result-file">🗂 Досье: ${escapeHtml(json.name || "конкурент")}</h3>`;
  html += overallBadge;
  html += card("Резюме", d.summary);
  html += card("Сильные стороны", d.strengths || []);
  html += card("Слабые стороны", d.weaknesses || []);
  html += card("Уникальные офферы", d.unique_offers || []);
  html += card("Рекомендации", d.recommendations || []);
  html += visualNote;

  if (json.parsed) html += renderParsed(json.parsed);

  const imgs = (json.images || []).filter((i) => i.success);
  if (imgs.length) {
    html += `<h3 class="result-file" style="margin-top:24px">Детализация по фото (${imgs.length})</h3>`;
    html += renderImageResults(json.images);
  }
  return html;
}

function renderParsed(parsed) {
  if (!parsed) return "";
  return `<dl class="parsed-info">
    ${parsed.title ? `<dt>Title</dt><dd>${escapeHtml(parsed.title)}</dd>` : ""}
    ${parsed.h1 ? `<dt>H1</dt><dd>${escapeHtml(parsed.h1)}</dd>` : ""}
    ${parsed.first_paragraph ? `<dt>Первый абзац</dt><dd>${escapeHtml(parsed.first_paragraph)}</dd>` : ""}
  </dl>`;
}

async function analyze() {
  hideError();
  setLoading(true);
  results.innerHTML = '<p class="placeholder">Загрузка…</p>';

  try {
    let response;

    if (activeTab === "text") {
      const text = textInput.value.trim();
      if (!text) throw new Error("Введите текст для анализа");
      response = await fetch(`${API}/analyze_text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
    } else if (activeTab === "image") {
      if (!selectedFiles.length) throw new Error("Загрузите изображение");
      const form = new FormData();
      selectedFiles.forEach((f) => form.append("files", f));
      response = await fetch(`${API}/analyze_image`, { method: "POST", body: form });
    } else if (activeTab === "url") {
      const url = urlInput.value.trim();
      if (!url) throw new Error("Введите URL");
      response = await fetch(`${API}/parse_demo`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
    } else if (activeTab === "arena") {
      const hasA = arenaTextA() || arenaUrlA() || arenaFilesA.length;
      const hasB = arenaTextB() || arenaUrlB() || arenaFilesB.length;
      if (!hasA || !hasB) throw new Error("Заполни данные для ОБОИХ конкурентов");
      const form = new FormData();
      form.append("name_a", val("arenaNameA") || "Конкурент А");
      form.append("text_a", val("arenaTextA"));
      form.append("url_a", val("arenaUrlA"));
      arenaFilesA.forEach((f) => form.append("images_a", f));
      form.append("name_b", val("arenaNameB") || "Конкурент Б");
      form.append("text_b", val("arenaTextB"));
      form.append("url_b", val("arenaUrlB"));
      arenaFilesB.forEach((f) => form.append("images_b", f));
      response = await fetch(`${API}/analyze_arena`, { method: "POST", body: form });
    } else {
      const name = dossierName.value.trim();
      if (!name) throw new Error("Укажите название конкурента");
      const hasText = dossierText.value.trim();
      const hasUrl = dossierUrl.value.trim();
      if (!hasText && !hasUrl && !dossierFiles.length && !dossierDocs.length)
        throw new Error("Добавьте хотя бы один источник: текст, URL, файл или фото");
      const form = new FormData();
      form.append("name", name);
      form.append("text", dossierText.value.trim());
      form.append("url", dossierUrl.value.trim());
      dossierFiles.forEach((f) => form.append("files", f));
      dossierDocs.forEach((f) => form.append("docs", f));
      response = await fetch(`${API}/analyze_dossier`, { method: "POST", body: form });
    }

    const json = await response.json();
    if (!json.success) throw new Error(json.error || "Ошибка анализа");

    if (activeTab === "image") {
      results.innerHTML = renderImageResults(json.results);
    } else if (activeTab === "url") {
      results.innerHTML = renderParsed(json.parsed) + renderTextAnalysis(json.data);
    } else if (activeTab === "dossier") {
      results.innerHTML = renderDossier(json);
    } else if (activeTab === "arena") {
      results.innerHTML = renderArena(json);
    } else {
      results.innerHTML = renderTextAnalysis(json.data);
    }

    loadHistory();
  } catch (err) {
    showError(err.message);
    results.innerHTML = '<p class="placeholder">Результаты появятся здесь после анализа</p>';
  } finally {
    setLoading(false);
  }
}

async function loadHistory() {
  try {
    const res = await fetch(`${API}/history`);
    const json = await res.json();
    if (!json.success) return;

    if (!json.history.length) {
      historyList.innerHTML = '<li class="placeholder" style="padding:1rem 0">История пуста</li>';
      return;
    }

    historyList.innerHTML = json.history
      .map(
        (h) => `<li class="history-item">
          <span class="history-item__type">${escapeHtml(h.type)}</span>
          <div class="history-item__time">${new Date(h.timestamp).toLocaleString("ru-RU")}</div>
          <div class="history-item__req">${escapeHtml(h.request_summary)}</div>
          <div class="history-item__resp">${escapeHtml(h.response_summary)}</div>
        </li>`
      )
      .join("");
  } catch {
    /* ignore */
  }
}

analyzeBtn.addEventListener("click", analyze);

historyToggle.addEventListener("click", () => {
  historyPanel.classList.remove("hidden");
  loadHistory();
});

closeHistory.addEventListener("click", () => {
  historyPanel.classList.add("hidden");
});

clearHistory.addEventListener("click", async () => {
  await fetch(`${API}/history`, { method: "DELETE" });
  loadHistory();
});

loadHistory();
