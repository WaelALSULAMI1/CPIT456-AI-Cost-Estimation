// Estima: the web frontend of the CPIT456 software estimation system.
// The page collects inputs, sends them to the FastAPI backend and displays the results.
// Every estimate is calculated by the backend's estimation engine (models/course_estimation.py);
// this file contains no estimation formulas and no fixed results.

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const API_STORAGE_KEY = "estima-api-base";
const HISTORY_STORAGE_KEY = "estima-history";
const HISTORY_LIMIT = 30;
// When the backend serves this page, the API is at the same address as the page.
const DEFAULT_API_BASE = location.protocol.startsWith("http") ? location.origin : "http://127.0.0.1:8000";
const START_COMMAND = "python -m uvicorn backend.main:app";

let apiBase = localStorage.getItem(API_STORAGE_KEY) || DEFAULT_API_BASE;
let historyItems = loadHistory();
let metadata = null; // GET /metadata: methods, engines, rating levels and language tables
let caseStudy = null; // GET /case-study: the calculated University Library case study
let language = "en";

const METHOD_LABELS = {
  sloc: "SLOC Productivity",
  fp: "Function Points",
  object: "Object Points",
  cocomo2_app: "COCOMO II Application Composition",
  basic: "COCOMO I Basic",
  intermediate: "COCOMO I Intermediate",
  detailed: "COCOMO I Detailed",
  cocomo2_early: "COCOMO II Early Design",
  cocomo2_post: "COCOMO II Post-Architecture",
  ai_nasa: "AI Historical — NASA93",
  ai_china: "AI Historical — China",
};
const RATING_LABELS = {
  xl: "Extra Low", vl: "Very Low", l: "Low", n: "Nominal", h: "High", vh: "Very High", xh: "Extra High",
};
const MODE_LABELS = { organic: "Organic", semidetached: "Semi-detached", embedded: "Embedded" };
const FP_CATEGORIES = [
  "EI — External inputs", "EO — External outputs", "EQ — Inquiries",
  "ILF — Internal logical files", "EIF — External interface files",
];
const OBJECT_COUNT_LABELS = [
  "Simple screens", "Medium screens", "Difficult screens",
  "Simple reports", "Medium reports", "Difficult reports", "3GL components",
];
// Case-study rows shown on the overview chart, as [method, engine]
const OVERVIEW_ROWS = [
  ["sloc", "formula"], ["basic", "formula"], ["intermediate", "formula"], ["cocomo2_post", "formula"], ["ai_china", "ai"],
];
const NAV_LABELS = {
  en: {
    navOverview: "Overview", navEstimate: "New estimation", navCompare: "Compare models",
    navCase: "Library case study", navHistory: "Estimation history", navGuide: "Method guide", navSettings: "API settings",
  },
  ar: {
    navOverview: "نظرة عامة", navEstimate: "تقدير جديد", navCompare: "مقارنة النماذج",
    navCase: "دراسة حالة المكتبة", navHistory: "سجل التقديرات", navGuide: "دليل الطرق", navSettings: "إعدادات API",
  },
};
const PAGE_TITLES = {
  overview: ["OVERVIEW", "Overview"],
  estimate: ["CALCULATION WORKSPACE", "New estimation"],
  compare: ["MODEL BENCHMARKING", "Compare models"],
  case: ["CALCULATED CASE STUDY", "Library case study"],
  history: ["LOCAL WORKSPACE", "Estimation history"],
  guide: ["REFERENCE LIBRARY", "Method guide"],
  settings: ["CONNECTION", "API settings"],
};

// ---------------------------------------------------------------- general helpers

function escapeHtml(value) {
  const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  return String(value ?? "").replace(/[&<>"']/g, character => entities[character]);
}

// The number in an input field, or undefined when the field is empty (then it is not sent).
function numberInput(id) {
  const element = $("#" + id);
  if (!element || element.value.trim() === "") return undefined;
  return Number(element.value);
}

function formatNumber(value, digits = 2) {
  if (value == null) return "—";
  return Number(value).toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function formatUsd(value) {
  return value == null ? "—" : "$" + formatNumber(value);
}

function toast(message, type = "") {
  const element = document.createElement("div");
  element.className = "toast " + type;
  element.textContent = message;
  $("#toastRegion").appendChild(element);
  setTimeout(() => element.remove(), 3600);
}

function loadHistory() {
  try {
    const saved = JSON.parse(localStorage.getItem(HISTORY_STORAGE_KEY) || "[]");
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}

function saveHistory(item) {
  historyItems = [item, ...historyItems].slice(0, HISTORY_LIMIT);
  localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(historyItems));
  renderHistory();
}

// Comma-separated numbers such as "15, 20, 40, 20, 5"; any non-numeric entry is an error.
function parseNumberList(id, label) {
  const entries = $("#" + id).value.split(",").map(entry => entry.trim());
  const numbers = entries.map(Number);
  if (entries.some(entry => entry === "") || numbers.some(number => !Number.isFinite(number))) {
    throw new Error(`${label} must be numbers separated by commas, for example 15, 20, 40, 20, 5.`);
  }
  return numbers;
}

// ---------------------------------------------------------------- API communication

async function request(path, body) {
  const response = await fetch(apiBase.replace(/\/+$/, "") + path, {
    method: body ? "POST" : "GET",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    // The backend reports every error as {"detail": "readable message"}.
    const detail = typeof data?.detail === "string" ? data.detail : `The API returned HTTP ${response.status}.`;
    throw new Error(detail);
  }
  return data;
}

// ---------------------------------------------------------------- navigation and language

function showPage(name) {
  if (!$("#page-" + name)) return;
  $$(".page").forEach(page => page.classList.toggle("active", page.id === "page-" + name));
  $$(".nav-link").forEach(button => button.classList.toggle("active", button.dataset.page === name));
  $("#pageEyebrow").textContent = PAGE_TITLES[name][0];
  $("#pageTitle").textContent = PAGE_TITLES[name][1];
  $("#sidebar").classList.remove("open");
  window.scrollTo({ top: 0, behavior: "smooth" });
  if (name === "case") renderCaseStudy();
  if (name === "history") renderHistory();
}

document.addEventListener("click", event => {
  const link = event.target.closest("[data-page]");
  if (link) {
    event.preventDefault();
    showPage(link.dataset.page);
  }
});
$("#mobileMenu").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
$("#topSettings").addEventListener("click", () => showPage("settings"));

// Switches the menu labels between English and Arabic; the page content stays in English.
$("#languageToggle").addEventListener("click", () => {
  language = language === "en" ? "ar" : "en";
  $(".app-shell").classList.toggle("rtl", language === "ar");
  document.documentElement.lang = language;
  document.documentElement.dir = language === "ar" ? "rtl" : "ltr";
  $$(".nav-link [data-i18n]").forEach(label => {
    label.textContent = NAV_LABELS[language][label.dataset.i18n];
  });
  $("#languageToggle").textContent = language === "ar" ? "EN" : "AR";
  toast(language === "ar" ? "تم تغيير لغة القائمة." : "Menu language changed.");
});

// ---------------------------------------------------------------- form building blocks

function numberField(id, label, value, help = "", options = {}) {
  const type = options.type ?? "number";
  const limits = type === "number"
    ? `min="${options.min ?? 0}" step="${options.step ?? "any"}" ${options.max !== undefined ? `max="${options.max}"` : ""}`
    : "";
  return `<label class="field">
      <span>${label}${options.required ? " <b>*</b>" : ""}</span>
      <input id="${id}" type="${type}" ${limits} value="${value ?? ""}" ${options.required ? "required" : ""}>
      ${help ? `<small>${help}</small>` : ""}
    </label>`;
}

// choices: a list of [value sent to the API, text shown to the user]
function selectField(id, label, choices, selected, help = "") {
  const options = choices
    .map(([value, text]) => `<option value="${escapeHtml(value)}" ${value === selected ? "selected" : ""}>${escapeHtml(text)}</option>`)
    .join("");
  return `<label class="field">
      <span>${label}</span>
      <select id="${id}">${options}</select>
      ${help ? `<small>${help}</small>` : ""}
    </label>`;
}

const ratingChoices = levels => levels.map(level => [level, RATING_LABELS[level] ?? level]);
const modeChoices = modes => modes.map(mode => [mode, MODE_LABELS[mode] ?? mode]);
const nominalRatings = table => Object.fromEntries(Object.keys(table).map(name => [name, "n"]));

function ratingsBlock(title, table, prefix) {
  const fields = Object.entries(table)
    .map(([name, levels]) => selectField(`${prefix}_${name}`, name.toUpperCase(), ratingChoices(levels), "n"))
    .join("");
  return `<div class="rating-block"><div class="rating-block-title">${title}</div><div class="rating-grid">${fields}</div></div>`;
}

function collectRatings(table, prefix) {
  return Object.fromEntries(Object.keys(table).map(name => [name, $(`#${prefix}_${name}`).value]));
}

function sizeField(label, value, min = "0.0000001") {
  const help = "Use the unit shown. The API validates the value.";
  return numberField("sizeInput", label, value, help, { required: true, min });
}

function modeField(modes, selected, help = "") {
  return selectField("mode", "Development mode", modeChoices(modes), selected, help);
}

function staffingFields() {
  const choices = [
    ["none", "Let the method determine it"],
    ["developers", "Number of developers"],
    ["schedule", "Known schedule (months)"],
  ];
  return `<div class="form-section">
      <div class="section-label"><span>+</span> OPTIONAL SCHEDULE INPUT</div>
      <div class="field-grid">
        ${selectField("staffingMode", "Schedule basis", choices, "none")}
        <div id="staffingValueWrap" class="hidden">${numberField("staffingValue", "Value", 6, "Provide a positive number.")}</div>
      </div>
    </div>`;
}

function bindStaffing() {
  const modeSelect = $("#staffingMode");
  if (!modeSelect) return;
  modeSelect.addEventListener("change", () => {
    $("#staffingValueWrap").classList.toggle("hidden", modeSelect.value === "none");
    $("#staffingValueWrap .field > span").textContent =
      modeSelect.value === "developers" ? "Number of developers" : "Schedule (months)";
  });
}

function collectStaffing(inputs) {
  const mode = $("#staffingMode")?.value;
  if (mode === "developers") inputs.developers = numberInput("staffingValue");
  if (mode === "schedule") inputs.schedule = numberInput("staffingValue");
}

// Switches between entering a size directly and calculating it from counts.
function toggleCountsMode(radioName, directBoxId, countsBoxId) {
  const useCounts = $(`input[name='${radioName}']:checked`).value === "counts";
  $("#" + directBoxId).hidden = useCounts;
  $("#" + countsBoxId).hidden = !useCounts;
  $("#sizeInput").required = !useCounts;
}

// ---------------------------------------------------------------- one form per estimation method
// Each form renders its input fields, optionally binds their events, and collects { size, inputs }.

const slocForm = {
  render: () => `<div class="field-grid">
      ${sizeField("Source lines of code (LOC)", 5722.2)}
      ${numberField("productivity", "Productivity (LOC / person-month)", 620, "Higher productivity reduces effort.",
        { required: true, min: "0.0000001" })}
    </div>${staffingFields()}`,
  collect: () => {
    const inputs = { productivity: numberInput("productivity") };
    collectStaffing(inputs);
    return { size: numberInput("sizeInput"), inputs };
  },
};

const functionPointForm = {
  render: () => {
    const countRows = FP_CATEGORIES.map((category, row) => {
      const cells = [0, 1, 2]
        .map(column => `<td><input type="number" min="0" step="1" value="0" data-fp-count="${row}-${column}"></td>`)
        .join("");
      return `<tr><td>${category}</td>${cells}</tr>`;
    }).join("");
    const gscFields = Array.from({ length: 14 }, (_, index) =>
      numberField(`gsc_${index}`, `GSC ${index + 1}`, 3, "Rating from 0 to 5.", { min: 0, max: 5, step: 1 })).join("");
    const effortChoices = [["productivity", "FP per person-month"], ["hours", "Hours per FP"]];
    const tableChoices = [["library_tool", "Course estimation tool"], ["fp_sheet", "Course FP sheet"]];
    return `<div class="inline-radio">
        <label><input type="radio" name="fpMode" value="direct" checked> Enter adjusted FP</label>
        <label><input type="radio" name="fpMode" value="counts"> Calculate from counts + GSC</label>
      </div>
      <div id="fpDirectBox" class="field-grid">${sizeField("Adjusted function points (FP)", 190.74)}</div>
      <div id="fpCountsBox" class="subtle-box" hidden>
        <div class="rating-block-title">Function counts · simple / average / complex</div>
        <table class="count-table">
          <thead><tr><th>Category</th><th>Simple</th><th>Average</th><th>Complex</th></tr></thead>
          <tbody>${countRows}</tbody>
        </table>
        <div class="rating-block-title gsc-title">14 General System Characteristics (0–5)</div>
        <div class="rating-grid">${gscFields}</div>
      </div>
      <div class="field-grid spaced-grid">
        ${selectField("fpEffortBasis", "Effort basis", effortChoices, "productivity")}
        <div id="fpProductivityWrap">${numberField("fpProductivity", "Productivity (FP / PM)", 6.5)}</div>
        <div id="fpHoursWrap" class="hidden">${numberField("hoursPerFp", "Hours per FP", 10)}</div>
      </div>
      <label class="toggle-row"><input id="fpLocToggle" type="checkbox"> Convert function points to LOC for cost-per-LOC reporting</label>
      <div id="fpLocBox" class="field-grid subtle-box" hidden>
        ${selectField("languageTable", "Language table", tableChoices, "library_tool")}
        ${selectField("languageSelect", "Language", [], "")}
      </div>${staffingFields()}`;
  },
  bind: () => {
    $$("input[name='fpMode']").forEach(radio =>
      radio.addEventListener("change", () => toggleCountsMode("fpMode", "fpDirectBox", "fpCountsBox")));
    $("#fpEffortBasis").addEventListener("change", () => {
      const useHours = $("#fpEffortBasis").value === "hours";
      $("#fpProductivityWrap").classList.toggle("hidden", useHours);
      $("#fpHoursWrap").classList.toggle("hidden", !useHours);
    });
    $("#fpLocToggle").addEventListener("change", () => {
      $("#fpLocBox").hidden = !$("#fpLocToggle").checked;
    });
    const fillLanguages = () => {
      const languages = metadata.language_tables[$("#languageTable").value];
      const preferred = languages.includes("Object-oriented languages") ? "Object-oriented languages" : languages[0];
      $("#languageSelect").innerHTML = languages
        .map(name => `<option ${name === preferred ? "selected" : ""}>${escapeHtml(name)}</option>`)
        .join("");
    };
    $("#languageTable").addEventListener("change", fillLanguages);
    fillLanguages();
  },
  collect: () => {
    const inputs = {};
    let size = numberInput("sizeInput");
    if ($("input[name='fpMode']:checked").value === "counts") {
      size = undefined;
      inputs.counts = FP_CATEGORIES.map((_, row) =>
        [0, 1, 2].map(column => Number($(`[data-fp-count="${row}-${column}"]`).value || 0)));
      inputs.factors = Array.from({ length: 14 }, (_, index) => Number($("#gsc_" + index).value || 0));
    }
    if ($("#fpEffortBasis").value === "hours") {
      inputs.hours_per_fp = numberInput("hoursPerFp");
    } else {
      inputs.productivity = numberInput("fpProductivity");
    }
    if ($("#fpLocToggle").checked) {
      inputs.language = $("#languageSelect").value;
      inputs.language_table = $("#languageTable").value;
    }
    collectStaffing(inputs);
    return { size, inputs };
  },
};

const objectPointForm = {
  render: () => {
    const countFields = OBJECT_COUNT_LABELS
      .map((label, index) => numberField(`obj_${index}`, label, 0, "Nonnegative whole number.", { min: 0, step: 1 }))
      .join("");
    const productivity = Object.entries(metadata.object_productivity);
    const productivityHelp = "Object points per person-month: "
      + productivity.map(([level, value]) => `${RATING_LABELS[level]} ${value}`).join(", ") + ".";
    const productivityChoices = ratingChoices(productivity.map(([level]) => level));
    return `<div class="inline-radio">
        <label><input type="radio" name="objectMode" value="direct" checked> Enter object points</label>
        <label><input type="radio" name="objectMode" value="counts"> Calculate from counts</label>
      </div>
      <div id="objectDirectBox" class="field-grid">${sizeField("Gross object points", 79)}</div>
      <div id="objectCountsBox" class="subtle-box" hidden><div class="rating-grid">${countFields}</div></div>
      <div class="field-grid spaced-grid">
        ${numberField("reuse", "Reuse (%)", 0, "0–100 percent.", { min: 0, max: 100 })}
        ${selectField("objectProductivity", "Developer productivity", productivityChoices, "n", productivityHelp)}
      </div>${staffingFields()}`;
  },
  bind: () => $$("input[name='objectMode']").forEach(radio =>
    radio.addEventListener("change", () => toggleCountsMode("objectMode", "objectDirectBox", "objectCountsBox"))),
  collect: () => {
    const inputs = { reuse: numberInput("reuse"), productivity: $("#objectProductivity").value };
    let size = numberInput("sizeInput");
    if ($("input[name='objectMode']:checked").value === "counts") {
      size = undefined;
      inputs.object_counts = OBJECT_COUNT_LABELS.map((_, index) => Number($("#obj_" + index).value || 0));
    }
    collectStaffing(inputs);
    return { size, inputs };
  },
};

const basicForm = {
  render: () => `<div class="field-grid">${sizeField("Project size (KLOC)", 5.7222)}${modeField(metadata.modes, "organic")}</div>`,
  collect: () => ({ size: numberInput("sizeInput"), inputs: { mode: $("#mode").value } }),
};

// COCOMO I forms with the 15 cost drivers (Intermediate and the NASA93 model).
function costDriverForm(getModes, defaultMode, defaultSize, modeHelp = "") {
  return {
    render: () => `<div class="field-grid">
        ${sizeField("Project size (KLOC)", defaultSize)}${modeField(getModes(), defaultMode, modeHelp)}
      </div>
      <details class="driver-details" open>
        <summary>COCOMO I cost drivers · 15 ratings</summary>
        ${ratingsBlock("Rate every cost driver", metadata.ratings.cocomo1, "c1")}
      </details>`,
    collect: () => ({
      size: numberInput("sizeInput"),
      inputs: { mode: $("#mode").value, drivers: collectRatings(metadata.ratings.cocomo1, "c1") },
    }),
  };
}

const detailedForm = {
  render: () => `<div class="field-grid">${sizeField("Project size (KLOC)", 5.7222)}${modeField(metadata.modes, "organic")}</div>
    <div class="field-grid spaced-grid">
      ${numberField("phaseShares", "Phase shares (%)", "15, 20, 40, 20, 5", "Comma-separated; must total 100.",
        { required: true, type: "text" })}
      ${numberField("phaseEafs", "Phase EAFs", "1, 1, 1, 1, 1", "One positive EAF per phase.", { required: true, type: "text" })}
    </div>`,
  collect: () => ({
    size: numberInput("sizeInput"),
    inputs: {
      mode: $("#mode").value,
      phase_shares: parseNumberList("phaseShares", "Phase shares"),
      phase_eafs: parseNumberList("phaseEafs", "Phase EAFs"),
    },
  }),
};

// COCOMO II Early Design and Post-Architecture: scale factors, effort multipliers and optional reuse.
function cocomoTwoForm(driverGroup) {
  // [field id, input name sent to the API, label, default value, help, limits]
  const reuseFields = [
    ["adaptedKloc", "adapted_kloc", "Adapted code size (KLOC)", 10, "Required when reuse is enabled.", {}],
    ["dm", "dm", "Design modified (DM %)", 10, "0–100 percent.", { max: 100 }],
    ["cm", "cm", "Code modified (CM %)", 10, "0–100 percent.", { max: 100 }],
    ["im", "im", "Integration modified (IM %)", 10, "0–100 percent.", { max: 100 }],
    ["aa", "aa", "Assessment & assimilation (AA)", 2, "0–8.", { max: 8 }],
    ["su", "su", "Software understanding (SU)", 20, "0–50.", { max: 50 }],
    ["unfm", "unfm", "Unfamiliarity (UNFM)", 0.5, "0–1.", { max: 1 }],
    ["at", "at", "Automatic translation (AT %)", 0, "0–100 percent.", { max: 100 }],
  ];
  return {
    render: () => {
      const drivers = metadata.ratings[driverGroup];
      const reuseInputs = reuseFields
        .map(([id, , label, value, help, limits]) => numberField(id, label, value, help, limits))
        .join("");
      return `<div class="field-grid">
          ${numberField("sizeInput", "New code size (KLOC)", 5.7222, "Enter 0 only when adapted code is supplied.",
            { required: true, min: 0 })}
          ${numberField("revl", "Requirements volatility (REVL %)", 0, "0–100 percent.", { min: 0, max: 100 })}
        </div>
        <details class="driver-details" open>
          <summary>COCOMO II scale factors · 5 ratings</summary>
          ${ratingsBlock("Scale factors", metadata.ratings.scale_factors, "scale")}
        </details>
        <details class="driver-details" open>
          <summary>Effort multipliers · ${Object.keys(drivers).length} ratings</summary>
          ${ratingsBlock("Effort multipliers", drivers, "c2")}
        </details>
        <label class="toggle-row"><input id="adaptedToggle" type="checkbox"> Include adapted / reused code</label>
        <div id="adaptedBox" class="subtle-box" hidden><div class="field-grid">${reuseInputs}</div></div>`;
    },
    bind: () => $("#adaptedToggle").addEventListener("change", () => {
      $("#adaptedBox").hidden = !$("#adaptedToggle").checked;
    }),
    collect: () => {
      const inputs = {
        scale_ratings: collectRatings(metadata.ratings.scale_factors, "scale"),
        drivers: collectRatings(metadata.ratings[driverGroup], "c2"),
        revl: numberInput("revl"),
      };
      if ($("#adaptedToggle").checked) {
        // Empty fields are left out, so the engine applies its own defaults or reports a missing value.
        inputs.adapted = Object.fromEntries(reuseFields.map(([id, name]) => [name, numberInput(id)]));
      }
      return { size: numberInput("sizeInput"), inputs };
    },
  };
}

const chinaForm = {
  render: () => `<div class="field-grid">${sizeField("Adjusted function points (FP)", 190.74)}</div>${staffingFields()}
    <div class="small-helper">The historical China model estimates effort hours from adjusted function points.
      Duration is available only when developers or a schedule is supplied.</div>`,
  collect: () => {
    const inputs = {};
    collectStaffing(inputs);
    return { size: numberInput("sizeInput"), inputs };
  },
};

const METHOD_FORMS = {
  sloc: slocForm,
  fp: functionPointForm,
  object: objectPointForm,
  cocomo2_app: objectPointForm,
  basic: basicForm,
  intermediate: costDriverForm(() => metadata.modes, "organic", 5.7222),
  detailed: detailedForm,
  cocomo2_early: cocomoTwoForm("early_design"),
  cocomo2_post: cocomoTwoForm("post_architecture"),
  ai_nasa: costDriverForm(() => metadata.ai_nasa_modes, "semidetached", 25, "NASA93 training data has no organic projects."),
  ai_china: chinaForm,
};

// ---------------------------------------------------------------- new estimation page

function renderMethodFields() {
  const form = METHOD_FORMS[$("#methodSelect").value];
  $("#methodFields").innerHTML =
    `<div class="form-section"><div class="section-label"><span>02</span> PROJECT INPUTS</div>${form.render()}</div>`;
  bindStaffing();
  form.bind?.();
}

function updateEngines() {
  const engines = metadata.methods[$("#methodSelect").value].engines;
  const engineSelect = $("#engineSelect");
  const previous = engineSelect.value;
  engineSelect.innerHTML = engines
    .map(engine => `<option value="${engine}">${engine === "ai" ? "Learned AI" : "Formula"}</option>`)
    .join("");
  engineSelect.value = engines.includes(previous) ? previous : engines[0];
  updateEngineHint();
}

function updateEngineHint() {
  const engines = metadata.methods[$("#methodSelect").value].engines;
  let hint = "Formula evaluates the documented equations; Learned AI uses the trained model parameters.";
  if (engines.length === 1 && engines[0] === "ai") {
    hint = "Historical model trained on real project data.";
  } else if (engines.length === 1) {
    hint = "This method is implemented using the formula engine only.";
  } else if ($("#engineSelect").value === "ai") {
    hint = "Uses the trained model parameters stored with the Python estimation engine.";
  }
  $("#engineHint").textContent = hint;
}

function buildEstimatePayload() {
  const method = $("#methodSelect").value;
  const { size, inputs } = METHOD_FORMS[method].collect();
  inputs.rate = numberInput("rateInput");
  inputs.hours_per_pm = numberInput("hoursPerPm");
  return { method, size, engine: $("#engineSelect").value, inputs };
}

function describeSize(result) {
  const parts = [];
  if (result.loc != null) parts.push(`${formatNumber(result.loc, 0)} LOC`);
  if (result.function_points != null) parts.push(`${formatNumber(result.function_points)} FP`);
  if (result.new_object_points != null) parts.push(`${formatNumber(result.new_object_points)} new object points`);
  return parts.join(" · ") || "—";
}

function warningList(warnings) {
  if (!warnings.length) return "";
  return `<div class="warning-list"><b>Model warnings</b><ul>${warnings.map(warning => `<li>${escapeHtml(warning)}</li>`).join("")}</ul></div>`;
}

function renderResult(result) {
  const metrics = [
    ["EFFORT", formatNumber(result.effort_pm), "person-months"],
    ["DURATION", formatNumber(result.duration_months), "months"],
    ["LABOR COST", formatNumber(result.labor_cost), "in your currency"],
    ["AVERAGE TEAM", formatNumber(result.average_team), "people"],
  ];
  const details = [
    ["Method", result.method],
    ["Engine", result.engine],
    ["Provenance", result.provenance],
    ["Software size", describeSize(result)],
    ["Effort (hours)", formatNumber(result.effort_hours)],
    ["Hours / PM", formatNumber(result.hours_per_pm)],
    ["Cost / LOC", formatNumber(result.cost_per_loc)],
    ["Cost / FP", formatNumber(result.cost_per_fp)],
    ["Duration basis", result.duration_basis || "Not determined"],
  ];
  const metricCards = metrics
    .map(([title, value, unit]) => `<div class="result-metric"><small>${title}</small><b>${value}</b><span>${unit}</span></div>`)
    .join("");
  const detailCells = details
    .map(([title, value]) => `<div class="detail-cell"><small>${title}</small><b>${escapeHtml(value ?? "—")}</b></div>`)
    .join("");
  $("#estimateOutput").innerHTML = `<article class="panel result-card">
      <div class="result-header">
        <div>
          <div class="eyebrow">ESTIMATION RESULT</div>
          <h3>${escapeHtml(METHOD_LABELS[result.method] ?? result.method)}</h3>
          <p>${escapeHtml(result.basis)}</p>
        </div>
        <span class="result-badge">${escapeHtml(result.provenance)}</span>
      </div>
      <div class="result-metrics">${metricCards}</div>
      <div class="result-details">${detailCells}</div>
      ${warningList(result.warnings ?? [])}
    </article>`;
}

function showError(target, title, message) {
  $(target).innerHTML = `<div class="error-card"><b>${escapeHtml(title)}</b><br>${escapeHtml(message)}</div>`;
}

$("#methodSelect").addEventListener("change", () => {
  updateEngines();
  renderMethodFields();
});
$("#engineSelect").addEventListener("change", updateEngineHint);
$("#resetEstimate").addEventListener("click", () => setTimeout(() => {
  if (!metadata) return;
  updateEngines();
  renderMethodFields();
  $("#estimateOutput").innerHTML = "";
}, 0));

$("#estimateForm").addEventListener("submit", async event => {
  event.preventDefault();
  const button = $("#estimateSubmit");
  button.disabled = true;
  button.textContent = "Calculating…";
  try {
    const payload = buildEstimatePayload();
    const result = await request("/estimate", payload);
    renderResult(result);
    saveHistory({
      date: new Date().toISOString(),
      method: payload.method,
      engine: payload.engine,
      effort_pm: result.effort_pm,
      duration_months: result.duration_months,
      labor_cost: result.labor_cost,
    });
    toast("Estimate completed successfully.");
    $("#estimateOutput").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    showError("#estimateOutput", "Estimation could not be completed.", error.message);
    toast("The estimate could not be calculated.", "error");
  } finally {
    button.disabled = false;
    button.innerHTML = "Calculate estimate <span>→</span>";
  }
});

// ---------------------------------------------------------------- compare page

// One request per selected method, all for the same project; COCOMO ratings are nominal.
function buildCompareRequests() {
  const kloc = numberInput("compareKloc");
  const functionPoints = numberInput("compareFp");
  const mode = $("#compareMode").value;
  const { ratings } = metadata;
  return $$(".compare-choice:checked").map(choice => {
    const [method, engine] = choice.value.split(":");
    const inputs = { rate: numberInput("compareRate"), function_points: functionPoints };
    let size = kloc;
    if (method === "basic") inputs.mode = mode;
    if (method === "intermediate" || method === "ai_nasa") {
      inputs.mode = mode;
      inputs.drivers = nominalRatings(ratings.cocomo1);
    }
    if (method === "cocomo2_early" || method === "cocomo2_post") {
      inputs.scale_ratings = nominalRatings(ratings.scale_factors);
      inputs.drivers = nominalRatings(method === "cocomo2_early" ? ratings.early_design : ratings.post_architecture);
    }
    if (method === "ai_china") {
      size = functionPoints;
      delete inputs.function_points;
    }
    return { method, size, engine, inputs };
  });
}

function renderCompare(results, requests) {
  const rows = results.map((result, index) => ({
    label: METHOD_LABELS[requests[index].method],
    engine: requests[index].engine,
    result,
    error: result.detail ?? null,
  }));
  const successful = rows.filter(row => !row.error);
  const tableRows = rows.map(row => {
    const values = row.error
      ? "<td>—</td><td>—</td><td>—</td><td>—</td>"
      : `<td>${formatNumber(row.result.effort_pm)}</td><td>${formatNumber(row.result.duration_months)}</td>
         <td>${formatNumber(row.result.average_team)}</td><td>${formatNumber(row.result.labor_cost)}</td>`;
    const errorRow = row.error
      ? `<tr><td colspan="6" class="row-error">Unavailable: ${escapeHtml(row.error)}</td></tr>`
      : "";
    return `<tr><td>${escapeHtml(row.label)}</td><td>${engineChip(row.engine)}</td>${values}</tr>${errorRow}`;
  }).join("");
  const warnings = successful.flatMap(row => row.result.warnings.map(warning => `${row.label}: ${warning}`));
  $("#compareOutput").innerHTML = `<article class="panel compare-results">
      <div class="panel-heading">
        <div>
          <div class="eyebrow">COMPARISON OUTPUT</div>
          <h3>${successful.length} successful · ${rows.length - successful.length} unavailable</h3>
          <p>All results came from the same comparison request.</p>
        </div>
        <button class="btn btn-soft" id="exportCompareCsv">↓ Export CSV</button>
      </div>
      <div class="compare-results-grid">
        <div class="table-scroll">
          <table class="data-table">
            <thead><tr><th>METHOD</th><th>ENGINE</th><th>EFFORT (PM)</th><th>DURATION</th><th>TEAM</th><th>LABOR COST</th></tr></thead>
            <tbody>${tableRows}</tbody>
          </table>
        </div>
        <div class="chart-wrap" id="compareChart"></div>
      </div>
      ${warningList(warnings)}
    </article>`;
  const chartItems = successful.map(row => ({
    label: row.label.replace("COCOMO ", ""), value: row.result.effort_pm, engine: row.engine,
  }));
  drawBarChart($("#compareChart"), chartItems, { compact: true });
  $("#exportCompareCsv").addEventListener("click", () => downloadCsv(
    "model-comparison.csv",
    ["Method", "Engine", "Effort PM", "Duration months", "Average team", "Labor cost", "Error"],
    rows.map(row => [row.label, row.engine, row.result.effort_pm, row.result.duration_months,
      row.result.average_team, row.result.labor_cost, row.error]),
  ));
}

$("#compareForm").addEventListener("submit", async event => {
  event.preventDefault();
  if (!metadata) {
    toast("Connect to the API first.", "error");
    return;
  }
  const requests = buildCompareRequests();
  if (!requests.length) {
    toast("Select at least one method.", "error");
    return;
  }
  const button = $("#compareSubmit");
  button.disabled = true;
  button.textContent = "Running comparison…";
  try {
    const response = await request("/estimate/compare", { estimates: requests });
    renderCompare(response.estimates, requests);
    toast("Comparison completed.");
    const successful = response.estimates.filter(result => !result.detail).length;
    if (successful) {
      saveHistory({ date: new Date().toISOString(), method: `Model comparison (${successful})`, engine: "mixed" });
    }
    $("#compareOutput").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    showError("#compareOutput", "Comparison could not be completed.", error.message);
    toast("Comparison request failed.", "error");
  } finally {
    button.disabled = false;
    button.innerHTML = "Run comparison <span>→</span>";
  }
});

function updateCompareCount() {
  $("#compareSelectionCount").textContent = $$(".compare-choice:checked").length + " methods selected";
}

// The NASA93 model only supports the modes present in its training data.
function updateNasaAvailability() {
  const supported = metadata ? metadata.ai_nasa_modes.includes($("#compareMode").value) : false;
  const option = $("#nasaCompareOption");
  const checkbox = $("input", option);
  option.style.opacity = supported ? "1" : ".45";
  checkbox.disabled = !supported;
  if (!supported) checkbox.checked = false;
  updateCompareCount();
}

$$(".compare-choice").forEach(choice => choice.addEventListener("change", updateCompareCount));
$("#compareMode").addEventListener("change", updateNasaAvailability);

// ---------------------------------------------------------------- charts and CSV export

function engineChip(engine) {
  return `<span class="engine-chip ${engine === "ai" ? "ai" : ""}">${engine === "ai" ? "LEARNED AI" : "FORMULA"}</span>`;
}

function drawBarChart(target, items, options = {}) {
  if (!items.length) {
    target.innerHTML = "<div class='small-helper'>No comparable results are available.</div>";
    return;
  }
  const width = options.compact ? 520 : 760;
  const rowHeight = options.compact ? 34 : 29;
  const labelWidth = options.compact ? 155 : 195;
  const top = 10;
  const height = top + items.length * rowHeight + 15;
  const barSpace = width - labelWidth - 25;
  const largest = Math.max(...items.map(item => item.value || 0), 1);
  const bars = items.map((item, index) => {
    const y = top + index * rowHeight;
    const barWidth = Math.max(2, barSpace * (item.value / largest));
    const color = item.engine === "ai" ? "#35bda9" : "#6e8ff0";
    const label = item.label.length > 23 ? item.label.slice(0, 21) + "…" : item.label;
    const valueX = Math.min(labelWidth + barWidth + 7, width - 28);
    return `<text x="${labelWidth - 10}" y="${y + 13}" text-anchor="end" fill="#8492a7" font-size="${options.compact ? 9 : 10}">${escapeHtml(label)}</text>
      <rect x="${labelWidth}" y="${y + 3}" width="${barSpace}" height="11" rx="5.5" fill="#f0f3f8"/>
      <rect x="${labelWidth}" y="${y + 3}" width="${barWidth}" height="11" rx="5.5" fill="${color}"/>
      <text x="${valueX}" y="${y + 13}" fill="#53647e" font-size="9" font-weight="700">${formatNumber(item.value)}</text>`;
  }).join("");
  target.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Effort comparison bar chart">${bars}</svg>`;
}

function downloadCsv(filename, headers, rows) {
  const quote = value => `"${String(value ?? "").replace(/"/g, '""')}"`;
  const csv = [headers, ...rows].map(row => row.map(quote).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

// ---------------------------------------------------------------- University Library case study

function findCaseRow(method, engine) {
  return caseStudy.estimates.find(row => row.method === method && row.engine === engine);
}

async function loadCaseStudy() {
  try {
    caseStudy = await request("/case-study");
  } catch (error) {
    caseStudy = null;
    toast("The case study could not be calculated: " + error.message, "error");
  }
  renderOverview();
  renderCaseStudy();
}

function renderOverview() {
  const texts = {
    statFp: "—", statFpNote: "Case study unavailable",
    statKloc: "—", statKlocNote: "Case study unavailable",
    statIntermediate: "—", statIntermediateNote: "Case study unavailable",
    statPost: "—", statPostNote: "Case study unavailable",
  };
  if (caseStudy) {
    const { size } = caseStudy;
    const intermediate = findCaseRow("intermediate", "formula");
    const post = findCaseRow("cocomo2_post", "formula");
    Object.assign(texts, {
      statFp: formatNumber(size.fp),
      statFpNote: `UFC ${formatNumber(size.ufc, 0)} × VAF ${formatNumber(size.vaf)}`,
      statKloc: formatNumber(size.kloc),
      statKlocNote: `${formatNumber(size.loc, 0)} estimated LOC`,
      statIntermediate: formatNumber(intermediate.effort_pm),
      statIntermediateNote: `${formatNumber(intermediate.duration_months)} months · ${formatNumber(intermediate.average_team)} people`,
      statPost: formatNumber(post.effort_pm),
      statPostNote: `${formatUsd(post.labor_cost)} estimated labor`,
    });
  }
  Object.entries(texts).forEach(([id, text]) => {
    $("#" + id).textContent = text;
  });
  if (!caseStudy) {
    $("#overviewChart").innerHTML = "<div class='small-helper'>Results appear when the API is connected.</div>";
    return;
  }
  drawBarChart($("#overviewChart"), OVERVIEW_ROWS.map(([method, engine]) => {
    const row = findCaseRow(method, engine);
    return { label: row.label, value: row.effort_pm, engine };
  }));
}

function renderCaseStudy() {
  const tableBody = $("#caseTable tbody");
  if (!caseStudy) {
    ["caseFp", "caseLoc", "caseMode"].forEach(id => {
      $("#" + id).textContent = "—";
    });
    ["caseFpNote", "caseLocNote", "caseAssumptions"].forEach(id => {
      $("#" + id).textContent = "Case study unavailable";
    });
    $("#caseChart").innerHTML = "<div class='small-helper'>The case study is calculated by the API. Connect to the API to see the results.</div>";
    tableBody.innerHTML = '<tr><td colspan="7" class="row-error">Case-study results are unavailable because the API cannot be reached.</td></tr>';
    $("#caseCount").textContent = "CASE-STUDY ESTIMATES";
    $("#caseNotApplicable").textContent = "";
    return;
  }
  const { size, assumptions, estimates } = caseStudy;
  $("#caseFp").textContent = formatNumber(size.fp);
  $("#caseFpNote").textContent = `Adjusted FP · UFC ${formatNumber(size.ufc, 0)} · VAF ${formatNumber(size.vaf)}`;
  $("#caseLoc").textContent = `${formatNumber(size.loc, 0)} LOC`;
  $("#caseLocNote").textContent = `${assumptions.language} (${assumptions.language_table} table)`;
  $("#caseMode").textContent = MODE_LABELS[assumptions.mode] ?? assumptions.mode;
  $("#caseAssumptions").textContent =
    `USD ${formatNumber(assumptions.rate_usd_per_pm, 0)} / PM · ${formatNumber(assumptions.hours_per_pm, 0)} hours / PM`;
  $("#caseCount").textContent = `${estimates.length} CALCULATED ESTIMATES`;
  $("#caseNotApplicable").textContent = Object.entries(caseStudy.not_applicable)
    .map(([label, reason]) => `${label} is not applicable: ${reason}.`)
    .join(" ");
  const filter = $("#caseEngineFilter").value;
  tableBody.innerHTML = estimates
    .filter(row => filter === "all" || row.engine === filter)
    .map(row => `<tr>
        <td>${escapeHtml(row.label)}</td><td>${engineChip(row.engine)}</td>
        <td>${formatNumber(row.effort_pm)}</td><td>${formatNumber(row.effort_hours)}</td>
        <td>${formatNumber(row.duration_months)}</td><td>${formatNumber(row.average_team)}</td>
        <td>${formatUsd(row.labor_cost)}</td>
      </tr>`)
    .join("");
  drawBarChart($("#caseChart"), estimates.map(row => ({
    label: `${row.label} · ${row.engine}`, value: row.effort_pm, engine: row.engine,
  })));
}

$("#caseEngineFilter").addEventListener("change", renderCaseStudy);
$("#exportCaseCsv").addEventListener("click", () => {
  if (!caseStudy) {
    toast("Connect to the API to calculate the case study first.", "error");
    return;
  }
  downloadCsv(
    "library-case-study.csv",
    ["Method", "Engine", "Effort PM", "Effort hours", "Duration months", "Average team", "Labor cost USD"],
    caseStudy.estimates.map(row => [row.label, row.engine, row.effort_pm, row.effort_hours,
      row.duration_months, row.average_team, row.labor_cost]),
  );
});

// ---------------------------------------------------------------- history

function renderHistory() {
  $("#historyCount").textContent = historyItems.length + " records";
  $("#historyEmpty").classList.toggle("show", historyItems.length === 0);
  $("#historyTableBody").innerHTML = historyItems.map(item => `<tr>
      <td>${escapeHtml(new Date(item.date).toLocaleString())}</td>
      <td>${escapeHtml(METHOD_LABELS[item.method] ?? item.method)}</td>
      <td>${item.engine === "mixed" ? "MIXED" : engineChip(item.engine)}</td>
      <td>${formatNumber(item.effort_pm)}</td>
      <td>${formatNumber(item.duration_months)}</td>
      <td>${formatNumber(item.labor_cost)}</td>
    </tr>`).join("");
}

$("#clearHistory").addEventListener("click", () => {
  if (!confirm("Clear the estimation history stored in this browser?")) return;
  historyItems = [];
  localStorage.removeItem(HISTORY_STORAGE_KEY);
  renderHistory();
  toast("Local history cleared.");
});

// ---------------------------------------------------------------- API connection

function setConnection(status, title, detail) {
  const states = {
    success: ["connected", "API connected"],
    error: ["disconnected", "API unavailable"],
    checking: ["checking", "Checking API…"],
  };
  const result = $("#connectionResult");
  result.className = "connection-result " + status;
  result.querySelector("b").textContent = title;
  result.querySelector("small").textContent = detail;
  const badge = $("#apiStatus");
  badge.className = "api-status " + states[status][0];
  badge.querySelector("span").textContent = states[status][1];
}

function setEstimateFormEnabled(enabled) {
  ["#methodSelect", "#engineSelect", "#estimateSubmit"].forEach(selector => {
    $(selector).disabled = !enabled;
  });
}

// Loads the supported methods and inputs from the API, then builds the forms and the case study.
async function connect() {
  setConnection("checking", "Checking connection…", apiBase);
  try {
    await request("/health");
    metadata = await request("/metadata");
  } catch {
    metadata = null;
    caseStudy = null;
    setConnection("error", "API not reachable", `Could not reach ${apiBase}. Start the application with: ${START_COMMAND}`);
    setEstimateFormEnabled(false);
    $("#methodFields").innerHTML = `<div class="error-card"><b>The estimation API is not available.</b><br>
      Start the application with <code>${START_COMMAND}</code>, then test the connection in API settings.</div>`;
    renderOverview();
    renderCaseStudy();
    return;
  }
  setConnection("success", "API connection successful", apiBase);
  setEstimateFormEnabled(true);
  updateEngines();
  renderMethodFields();
  updateNasaAvailability();
  await loadCaseStudy();
}

$("#saveApi").addEventListener("click", async () => {
  const value = $("#apiBaseInput").value.trim().replace(/\/+$/, "");
  if (!/^https?:\/\//i.test(value)) {
    toast("Enter a valid http:// or https:// URL.", "error");
    return;
  }
  apiBase = value;
  localStorage.setItem(API_STORAGE_KEY, apiBase);
  await connect();
});
$("#testApi").addEventListener("click", connect);

$("#apiBaseInput").value = apiBase;
renderHistory();
updateCompareCount();
connect();
