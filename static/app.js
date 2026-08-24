// No state is persisted anywhere -- everything here lives only in the
// current page load. No localStorage, no cookies, no analytics.

const typeSelect = document.getElementById("intervention_type");
const nameSelect = document.getElementById("intervention_name");
const trimesterSelect = document.getElementById("trimester");
const gestWeekInput = document.getElementById("gestational_week");
const derivedNote = document.getElementById("derived_trimester");
const trimesterInputDiv = document.getElementById("trimester_input");
const weekInputDiv = document.getElementById("week_input");
const searchBtn = document.getElementById("search_btn");
const resultArea = document.getElementById("result_area");
const stageModeRadios = document.getElementsByName("stage_mode");

let derivedTrimester = null;

function currentTrimester() {
  const mode = [...stageModeRadios].find((r) => r.checked).value;
  if (mode === "trimester") {
    return trimesterSelect.value ? parseInt(trimesterSelect.value, 10) : null;
  }
  return derivedTrimester;
}

function updateSearchEnabled() {
  searchBtn.disabled = !(typeSelect.value && nameSelect.value && currentTrimester());
}

typeSelect.addEventListener("change", async () => {
  nameSelect.innerHTML = "<option value=''>Loading&hellip;</option>";
  nameSelect.disabled = true;
  updateSearchEnabled();

  if (!typeSelect.value) {
    nameSelect.innerHTML = "<option value=''>Select intervention type first&hellip;</option>";
    return;
  }

  const res = await fetch(`/api/interventions?intervention_type=${encodeURIComponent(typeSelect.value)}`);
  const items = await res.json();

  nameSelect.innerHTML = "<option value=''>Select intervention&hellip;</option>";
  for (const item of items) {
    const opt = document.createElement("option");
    opt.value = item.intervention_name;
    opt.textContent = item.intervention_name;
    nameSelect.appendChild(opt);
  }
  nameSelect.disabled = false;
  updateSearchEnabled();
});

nameSelect.addEventListener("change", updateSearchEnabled);
trimesterSelect.addEventListener("change", updateSearchEnabled);

for (const radio of stageModeRadios) {
  radio.addEventListener("change", () => {
    const useWeek = radio.value === "week" && radio.checked;
    if (radio.checked) {
      trimesterInputDiv.hidden = radio.value !== "trimester";
      weekInputDiv.hidden = radio.value !== "week";
    }
    updateSearchEnabled();
  });
}

gestWeekInput.addEventListener("input", async () => {
  const week = parseInt(gestWeekInput.value, 10);
  derivedTrimester = null;
  derivedNote.textContent = "";

  if (!week) {
    updateSearchEnabled();
    return;
  }

  const res = await fetch(`/api/gestational-week-to-trimester?week=${week}`);
  const data = await res.json();

  if (res.ok) {
    derivedTrimester = data.trimester;
    derivedNote.textContent = `Week ${data.week} → Trimester ${data.trimester}.`;
  } else {
    derivedNote.textContent = data.error;
  }
  updateSearchEnabled();
});

function statusLabel(status) {
  const labels = {
    safe: "Safe",
    caution: "Caution",
    contraindicated: "Contraindicated",
    insufficient_guidance: "Insufficient guidance",
    EXAMPLE_NEEDS_CLINICAL_REVIEW: "Example — needs clinical review",
  };
  return labels[status] || status;
}

function statusClass(status) {
  return "status-" + status.toLowerCase();
}

function renderResults(data) {
  resultArea.innerHTML = "";

  if (data.status === "insufficient_guidance") {
    const div = document.createElement("div");
    div.className = "insufficient-card";
    div.innerHTML = `
      <strong>Insufficient guidance.</strong>
      No knowledge-base entry exists for
      <strong>${escapeHtml(data.query.intervention_name)}</strong>
      at trimester ${data.query.trimester}. This tool does not guess or interpolate
      between trimesters &mdash; consult MDT/INCIP-ABCIP or the primary guideline directly.
    `;
    resultArea.appendChild(div);
    return;
  }

  for (const entry of data.results) {
    const card = document.createElement("div");
    card.className = "result-card";

    const isPlaceholder = entry.status === "EXAMPLE_NEEDS_CLINICAL_REVIEW";

    card.innerHTML = `
      ${isPlaceholder ? '<span class="placeholder-flag">⚠ Placeholder data — not clinically verified. Do not use.</span>' : ""}
      <span class="status-pill ${statusClass(entry.status)}">${statusLabel(entry.status)}</span>
      <p class="notes">${escapeHtml(entry.notes)}</p>
      <div class="citation">
        <div><strong>Source:</strong> ${escapeHtml(entry.source_citation)}</div>
        <div><strong>Reference:</strong> ${escapeHtml(entry.source_url_or_doi)}</div>
        <div><strong>Last verified:</strong> ${entry.last_verified_date || "not yet verified"}</div>
      </div>
    `;
    resultArea.appendChild(card);
  }
}

function renderError(message) {
  resultArea.innerHTML = `<div class="error-card">${escapeHtml(message)}</div>`;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

searchBtn.addEventListener("click", async () => {
  const trimester = currentTrimester();
  const params = new URLSearchParams({
    intervention_type: typeSelect.value,
    intervention_name: nameSelect.value,
    trimester: trimester,
  });

  const res = await fetch(`/api/lookup?${params.toString()}`);
  const data = await res.json();

  if (!res.ok) {
    renderError(data.error || "Something went wrong.");
    return;
  }
  renderResults(data);
});

fetch("/api/meta")
  .then((r) => r.json())
  .then((meta) => {
    document.getElementById("kb_version").textContent = meta.schema_version || "unknown";
  });
