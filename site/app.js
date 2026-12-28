"use strict";

const STATUS = {
  raw: "Raw data", processed: "Processed only", controlled: "Controlled access", on_request: "On request",
  not_deposited: "Not deposited", unclear: "Unclear", public_reuse: "Re-analysis only", not_used: "Mention only",
};
const FACETS = [
  { id: "s", label: "Data availability", get: r => [r.s], name: v => STATUS[v] || v, open: true, order: Object.keys(STATUS) },
  { id: "ti", label: "Tissue", get: r => r.dti || (r.tia.length ? r.tia : [r.ti]), name: pretty, open: true },
  { id: "pl", label: "Platform", get: r => r.dpl || (r.pl.length ? r.pl : [r.mp]), name: v => v, open: true },
  { id: "sp", label: "Species", get: r => r.dsp || r.sp, name: cap },
  { id: "c", label: "Condition", get: r => [r.c], name: pretty },
  { id: "res", label: "Resolution", get: r => [r.res], name: v => ({ spot: "Spot", subcellular: "Subcellular", near_cellular: "Near-cellular" })[v] || v },
  { id: "prep", label: "Sample preparation", get: r => [r.prep], name: v => ({ FFPE: "FFPE", fresh_frozen: "Fresh frozen", both: "FFPE and frozen" })[v] || v },
  { id: "y", label: "Year", get: r => [r.y && String(r.y)], name: v => v, order: "desc" },
  { id: "cf", label: "Confidence", get: r => [r.cf], name: cap, order: ["high", "medium", "low"] },
];
const DEFAULT = { s: ["raw", "processed"] };
const PAGE = 60;

let DATA = [], state = { f: {}, q: "", sort: "year" }, shown = PAGE;
const $ = id => document.getElementById(id);

function pretty(v) { return v ? cap(String(v).replace(/_/g, " ")) : v; }
function cap(v) { return v ? v.charAt(0).toUpperCase() + v.slice(1) : v; }
function esc(s) { return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]); }
function vals(f, r) { return f.get(r).filter(v => v != null && v !== ""); }

function searchText(r) {
  return r._q || (r._q = [r.id, ...(r.al || []), r.t, r.j, r.td, r.dd, r.pan, r.op, r.ru, r.no, r.doi, r.pmid, r.ti, r.mp, ...r.pl, ...r.sp,
    ...r.l.map(l => l[1])].filter(Boolean).join(" ").toLowerCase());
}
function matches(r, skip) {
  for (const f of FACETS) {
    if (f.id === skip) continue;
    const sel = state.f[f.id];
    if (sel && sel.length && !vals(f, r).some(v => sel.includes(v))) return false;
  }
  if (state.q) {
    const t = searchText(r);
    for (const w of state.q.toLowerCase().split(/\s+/).filter(Boolean)) if (!t.includes(w)) return false;
  }
  return true;
}

function renderFacets() {
  const box = $("facets");
  const prevOpen = Object.fromEntries([...box.querySelectorAll(".facet")].map(n => [n.dataset.id, n.open]));
  box.querySelectorAll(".facet").forEach(n => n.remove());
  for (const f of FACETS) {
    const all = new Map(), cur = new Map();
    for (const r of DATA) for (const v of vals(f, r)) all.set(v, 0);
    for (const r of DATA) if (matches(r, f.id)) for (const v of new Set(vals(f, r))) cur.set(v, (cur.get(v) || 0) + 1);
    let keys = [...all.keys()];
    if (Array.isArray(f.order)) keys.sort((a, b) => f.order.indexOf(a) - f.order.indexOf(b));
    else if (f.order === "desc") keys.sort((a, b) => b.localeCompare(a));
    else keys.sort((a, b) => (cur.get(b) || 0) - (cur.get(a) || 0) || String(a).localeCompare(b));
    const sel = state.f[f.id] || [];
    const d = document.createElement("details");
    d.className = "facet"; d.dataset.id = f.id;
    d.open = f.id in prevOpen ? prevOpen[f.id] : (!!f.open || sel.length > 0);
    d.innerHTML = `<summary>${esc(f.label)}${sel.length ? ` (${sel.length})` : ""}</summary><div class="opts">` +
      keys.map(v => {
        const n = cur.get(v) || 0;
        return `<label class="opt${n ? "" : " zero"}"><input type="checkbox" data-f="${f.id}" value="${esc(v)}"${sel.includes(v) ? " checked" : ""}>` +
          `<span class="lab">${esc(f.name(v))}</span><span class="n">${n.toLocaleString("en")}</span></label>`;
      }).join("") + "</div>";
    box.appendChild(d);
  }
}

function link(l) {
  const [repo, acc, url] = l;
  let href = url;
  if (!href && acc) {
    if (/^GSE\d+$/i.test(acc)) href = `https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=${acc}`;
    else if (/^10\./.test(acc)) href = `https://doi.org/${acc}`;
    else if (/^E-[A-Z]{4}-\d+$/.test(acc)) href = `https://www.ebi.ac.uk/biostudies/arrayexpress/studies/${acc}`;
    else if (/^PRJ[A-Z]{2}\d+$/.test(acc)) href = `https://www.ncbi.nlm.nih.gov/bioproject/${acc}`;
  }
  const kind = { spatial_raw: "spatial raw", spatial_processed: "spatial processed", scrna: "scRNA" }[l[3]] || "";
  const label = esc(acc || repo || "link") + `<span class="k">${kind}${l[4] ? "" : " · unverified"}</span>`;
  return href && /^https?:\/\//.test(href) ? `<a href="${esc(href)}" target="_blank" rel="noopener">${label}</a>` : `<span>${label}</span>`;
}
function paperLinks(r) {
  const a = [];
  if (r.doi) a.push(`<a href="https://doi.org/${esc(r.doi)}" target="_blank" rel="noopener">DOI</a>`);
  if (r.pmid) a.push(`<a href="https://pubmed.ncbi.nlm.nih.gov/${esc(r.pmid)}/" target="_blank" rel="noopener">PubMed</a>`);
  if (r.pmc) a.push(`<a href="https://pmc.ncbi.nlm.nih.gov/articles/${esc(r.pmc)}/" target="_blank" rel="noopener">PMC full text</a>`);
  return a.join("");
}
function row(r) {
  const dd = (k, v, wide) => v ? `<div${wide ? ' class="wide"' : ""}><dt>${k}</dt><dd>${esc(v)}</dd></div>` : "";
  const spatial = r.l.filter(l => String(l[3]).startsWith("spatial")), other = r.l.filter(l => !String(l[3]).startsWith("spatial"));
  return `<details class="card"><summary>
    <div><div class="ttl">${esc(r.t)}</div><div class="meta">${esc(r.j || "")}${r.y ? " · " + r.y : ""}${r.pre ? " · preprint" : ""}</div></div>
    <div class="cell">${esc(pretty(r.ti))}<small>${esc(r.sp.map(cap).join(", "))}</small></div>
    <div class="cell hide-sm">${esc(r.mp || r.pl.join(", ") || "None")}<small>${esc(pretty(r.res) || "")}</small></div>
    <div class="cell"><span class="badge b-${r.s}">${STATUS[r.s]}</span>${r.cf === "low" ? '<span class="low">low confidence</span>' : ""}</div>
  </summary><dl class="detail">
    ${spatial.length ? `<div class="wide"><dt>Spatial data</dt><dd class="dl">${spatial.map(link).join("")}</dd></div>` : ""}
    ${other.length ? `<div class="wide"><dt>Other deposits</dt><dd class="dl">${other.map(link).join("")}</dd></div>` : ""}
    <div class="wide"><dt>Paper</dt><dd class="dl">${paperLinks(r) || "–"}</dd></div>
    <div class="wide"><dt>Atlas ID</dt><dd><code>${r.id}</code> · cite as: Spatial Transcriptomics Data Atlas, record ${r.id}, https://doi.org/10.5281/zenodo.24391974</dd></div>
    ${dd("Tissue detail", r.td)}${dd("Disease", r.dd)}${dd("Condition", pretty(r.c))}
    ${dd("Platforms", r.pl.join(", "))}${dd("Panel", r.pan)}${dd("Sections", r.ns)}
    ${dd("Sample type", pretty(r.st))}${dd("Preparation", pretty(r.prep))}${dd("Other assays", r.op)}
    ${dd("All tissues", r.tia.map(pretty).join(", "))}${dd("Re-used datasets", r.ru, true)}${dd("Curation note", r.no, true)}
  </dl></details>`;
}

function filtered() {
  const rows = DATA.filter(r => matches(r));
  const by = {
    year: (a, b) => (b.y || 0) - (a.y || 0),
    tissue: (a, b) => String(a.ti).localeCompare(b.ti) || (b.y || 0) - (a.y || 0),
    platform: (a, b) => String(a.mp || "~").localeCompare(b.mp || "~") || (b.y || 0) - (a.y || 0),
  }[state.sort];
  return rows.sort(by);
}
function render() {
  const rows = filtered();
  $("count").textContent = `${rows.length.toLocaleString("en")} studies`;
  $("list").innerHTML = rows.length ? rows.slice(0, shown).map(row).join("") : '<div class="empty">No study matches these filters.</div>';
  $("more").hidden = rows.length <= shown;
  $("more").textContent = `Show more (${(rows.length - shown).toLocaleString("en")} left)`;
  renderFacets();
  writeHash();
}

function writeHash() {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(state.f)) if (v.length) p.set(k, v.join("|"));
  if (state.q) p.set("q", state.q);
  if (state.sort !== "year") p.set("sort", state.sort);
  history.replaceState(null, "", "#" + p.toString());
}
function readHash() {
  const h = location.hash.slice(1);
  if (!h) { state.f = JSON.parse(JSON.stringify(DEFAULT)); return; }
  const p = new URLSearchParams(h);
  state.f = {};
  for (const f of FACETS) if (p.get(f.id)) state.f[f.id] = p.get(f.id).split("|");
  state.q = p.get("q") || ""; state.sort = p.get("sort") || "year";
}

function csv() {
  const cols = ["atlas_id", "title", "journal", "year", "doi", "pmid", "tissue", "all_tissues", "tissue_detail", "species", "condition",
    "disease", "main_platform", "platforms", "resolution", "panel", "preparation", "data_status", "spatial_data", "confidence"];
  const q = v => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [cols.join(",")].concat(filtered().map(r => [r.id, r.t, r.j, r.y, r.doi, r.pmid, r.ti, r.tia.join("; "), r.td,
    r.sp.join("; "), r.c, r.dd, r.mp, r.pl.join("; "), r.res, r.pan, r.prep, STATUS[r.s],
    r.l.filter(l => String(l[3]).startsWith("spatial")).map(l => l[2] || l[1]).join(" "), r.cf].map(q).join(",")));
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" }));
  a.download = "spatial-atlas-selection.csv"; a.click();
}

function stats() {
  const n = s => DATA.filter(r => r.s === s).length;
  const tissues = new Set(DATA.filter(r => r.s === "raw" || r.s === "processed").map(r => r.ti));
  $("stats").innerHTML = [
    [DATA.length, "studies read"], [n("raw") + n("processed"), "with downloadable spatial data"],
    [n("raw"), "with raw spatial files"], [tissues.size, "tissues covered"],
  ].map(([v, l]) => `<div class="stat"><b>${v.toLocaleString("en")}</b><span>${l}</span></div>`).join("");
}

$("facets").addEventListener("change", e => {
  const i = e.target; if (!i.dataset.f) return;
  const sel = new Set(state.f[i.dataset.f] || []);
  i.checked ? sel.add(i.value) : sel.delete(i.value);
  state.f[i.dataset.f] = [...sel]; shown = PAGE; render();
});
let t; $("q").addEventListener("input", e => { clearTimeout(t); t = setTimeout(() => { state.q = e.target.value.trim(); shown = PAGE; render(); }, 180); });
$("sort").addEventListener("change", e => { state.sort = e.target.value; render(); });
$("reset").addEventListener("click", () => { state = { f: JSON.parse(JSON.stringify(DEFAULT)), q: "", sort: "year" }; $("q").value = ""; $("sort").value = "year"; shown = PAGE; render(); });
$("more").addEventListener("click", () => { shown += PAGE; render(); });
$("csv").addEventListener("click", csv);
document.querySelectorAll("button.copy").forEach((b) => b.addEventListener("click", () => {
  navigator.clipboard.writeText($(b.dataset.copy).textContent).then(() => { const t = b.textContent; b.textContent = "Copied"; setTimeout(() => (b.textContent = t), 1500); });
}));

fetch("data/atlas.json").then(r => r.json()).then(d => {
  DATA = d.studies; $("gen").textContent = d.generated;
  for (const [old, id] of Object.entries(d.aliases || {})) (DATA.find(r => r.id === id).al ||= []).push(old);
  readHash(); $("q").value = state.q; $("sort").value = state.sort;
  stats(); render();
}).catch(() => { $("list").innerHTML = '<div class="empty">Could not load the atlas data.</div>'; });
