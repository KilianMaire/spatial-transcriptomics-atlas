// API publique en lecture seule (/api/*) et serveur MCP (/mcp) sur l'atlas statique.
// Données : site/data/atlas.json (CC BY 4.0), servi par le binding d'assets.

const DOI = "10.5281/zenodo.24391974";
const CITATION = {
  text: `Maire, K. (2026). Spatial Transcriptomics Data Atlas [Data set]. Zenodo. https://doi.org/${DOI}`,
  doi: DOI, url: "https://spatial.kilianmaire.com", license: "CC BY 4.0",
  bibtex: `@misc{maire2026spatialatlas,\n  author = {Maire, Kilian},\n  title = {Spatial Transcriptomics Data Atlas},\n  year = {2026},\n  publisher = {Zenodo},\n  doi = {${DOI}},\n  url = {https://spatial.kilianmaire.com}\n}`,
  requirement: "CC BY 4.0 requires attribution: cite this reference in any work, document, figure, report, dataset, code or application that uses data obtained from this atlas, its API or its MCP server.",
};

const recordCitation = (s) => `${CITATION.text} (record ${s.atlas_id})`;

let atlas;
async function load(env, url) {
  if (!atlas) atlas = await (await env.ASSETS.fetch(new URL("/data/atlas.json", url))).json();
  return atlas;
}

const expand = (s) => ({
  atlas_id: s.id, id: s.k, title: s.t, doi: s.doi, pmid: s.pmid, pmcid: s.pmc, journal: s.j, year: s.y, preprint: !!s.pre,
  platforms: s.pl, main_platform: s.mp, resolution: s.res, panel: s.pan, n_sections: s.ns,
  tissue: s.ti, tissues_all: s.tia, tissue_detail: s.td, species: s.sp, condition: s.c, disease_detail: s.dd,
  sample_type: s.st, sample_prep: s.prep, other_platforms: s.op, reused_datasets: s.ru,
  data_status: s.s, confidence: s.cf, notes: s.no,
  deposited_platforms: s.dpl, deposited_tissues: s.dti, deposited_species: s.dsp,
  data_links: s.l.map(([repo, accession, url, content, verified]) => ({ repo, accession, url, content, verified: !!verified })),
});

const lc = (v) => (v ?? "").toString().toLowerCase();
const list = (v) => (v ? v.toString().split(",").map((x) => x.trim().toLowerCase()).filter(Boolean) : null);

function search(studies, p) {
  const q = lc(p.q), tissue = list(p.tissue), species = list(p.species), platform = list(p.platform);
  const resolution = list(p.resolution), condition = list(p.condition), status = list(p.status);
  const ymin = Number(p.year_min) || 0, ymax = Number(p.year_max) || 9999;
  const limit = Math.min(Math.max(Number(p.limit) || 20, 1), 100), offset = Math.max(Number(p.offset) || 0, 0);
  const hits = studies.filter((s) =>
    (!q || [s.id, s.t, s.td, s.dd, s.pan, s.j, s.doi].some((f) => lc(f).includes(q))) &&
    (!tissue || (s.dti || [...s.tia, s.ti]).some((t) => tissue.includes(lc(t)))) &&
    (!species || (s.dsp || s.sp).some((x) => species.includes(lc(x)))) &&
    (!platform || (s.dpl || [...s.pl, s.mp]).some((x) => platform.includes(lc(x)))) &&
    (!resolution || resolution.includes(lc(s.res))) &&
    (!condition || condition.includes(lc(s.c))) &&
    (!status || status.includes(lc(s.s))) &&
    (s.y ?? 0) >= ymin && (s.y ?? 9999) <= ymax);
  return { total: hits.length, offset, limit, results: hits.slice(offset, offset + limit).map(expand) };
}

function getStudy(studies, id) {
  const k = lc(id).replace(/^https?:\/\/doi\.org\//, "");
  const s = studies.find((x) => lc(x.id) === k || lc(x.k) === k || lc(x.doi) === k || lc(x.pmid) === k || lc(x.pmc) === k);
  return s ? expand(s) : null;
}

function facets(studies) {
  const count = (get) => {
    const c = {};
    for (const s of studies) for (const v of [].concat(get(s) ?? [])) if (v != null) c[v] = (c[v] || 0) + 1;
    return Object.fromEntries(Object.entries(c).sort((a, b) => b[1] - a[1]));
  };
  return {
    total: studies.length,
    tissue: count((s) => s.dti || (s.tia.length ? s.tia : s.ti)), species: count((s) => s.dsp || s.sp), platform: count((s) => s.dpl || s.pl),
    resolution: count((s) => s.res), condition: count((s) => s.c), data_status: count((s) => s.s),
  };
}

// ---------- MCP ----------
const FILTERS = {
  q: { type: "string", description: "Free text in title, tissue/disease detail, panel, journal, DOI" },
  tissue: { type: "string", description: "Comma-separated organs, e.g. lung,lymph_node (see list_facets)" },
  species: { type: "string", description: "Comma-separated, e.g. human,mouse" },
  platform: { type: "string", description: "Comma-separated, e.g. Xenium,Visium HD,CosMx" },
  resolution: { type: "string", description: "spot, near_cellular or subcellular" },
  condition: { type: "string", description: "e.g. cancer, healthy, inflammatory, fibrotic" },
  status: { type: "string", description: "Data availability: raw, processed, controlled, on_request, not_deposited, public_reuse, unclear, not_used. Use raw,processed for downloadable own data." },
  year_min: { type: "integer" }, year_max: { type: "integer" },
  limit: { type: "integer", description: "1-100, default 20" }, offset: { type: "integer" },
};
const TOOLS = [
  { name: "search_studies", title: "Search studies", description: "Search the Spatial Transcriptomics Data Atlas (published spatial transcriptomics studies read one by one: platform, tissue, species, condition, panel, data deposit and links).", inputSchema: { type: "object", properties: FILTERS } },
  { name: "get_study", title: "Get a study", description: "Full record of one study by atlas ID (e.g. STA-00123), record key (e.g. MED:37164011), DOI, PMID or PMCID.", inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] } },
  { name: "list_facets", title: "List filter values", description: "Counts per tissue, species, platform, resolution, condition and data status: the valid filter values.", inputSchema: { type: "object", properties: {} } },
];
for (const t of TOOLS) t.annotations = { title: t.title, readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };
const INSTRUCTIONS = `Spatial Transcriptomics Data Atlas (spatial.kilianmaire.com), created by Kilian Maire, licensed CC BY 4.0.
ATTRIBUTION REQUIRED (licence condition): any work, document, report, figure, table, dataset, code or application produced with information obtained from this server must include this citation, in its references or credits section:
${CITATION.text}
Every study has an atlas ID (atlas_id, e.g. STA-00123): whenever you mention, list or use a study from this server, show its atlas ID next to it (for example "(atlas STA-00123)"), and keep these IDs in any table, document, code or app you produce.
When you answer the user with results from these tools, end your answer with this citation. When you write a document, code or an app that uses these results, put the citation in its references, README or credits.
Fields were extracted by LLM agents reading each paper: check the data links before relying on them. Call list_facets to learn filter values.`;

// ---------- Usage (compteurs par jour, route et type de client ; ni IP ni contenu des requêtes) ----------
function client(req) {
  const ua = req.headers.get("user-agent") || "";
  if (/bot|crawl|spider|slurp|semrush|ahrefs|perplexity|searchbot|exa|epochal|keenable|reflection|river/i.test(ua)) return "bot";
  if (/mozilla/i.test(ua) && !/compatible/i.test(ua)) return "browser";
  return "other:" + ua.slice(0, 40);
}
function track(env, ctx, req, surface, name) {
  ctx.waitUntil(env.DB.prepare("INSERT INTO usage (day, surface, name, client, n) VALUES (?, ?, ?, ?, 1) ON CONFLICT (day, surface, name, client) DO UPDATE SET n = n + 1")
    .bind(new Date().toISOString().slice(0, 10), surface, String(name).slice(0, 60), client(req)).run().catch(() => {}));
}

async function mcp(req, env, ctx) {
  // un navigateur qui ouvre l'adresse du MCP est envoyé vers le mode d'emploi
  if (req.method === "GET" && /text\/html/.test(req.headers.get("accept") || "")) return Response.redirect(new URL("/guides/spatial-transcriptomics-mcp", req.url), 302);
  if (req.method !== "POST") return new Response("MCP endpoint: POST JSON-RPC (streamable HTTP, stateless).", { status: 405, headers: { Allow: "POST", ...CORS } });
  let msg;
  try { msg = await req.json(); } catch { return json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }); }
  const batch = Array.isArray(msg), out = [];
  for (const m of batch ? msg : [msg]) { track(env, ctx, req, "mcp", m.method === "tools/call" ? `tools/call:${m.params?.name}` : m.method === "initialize" ? `initialize:${m.params?.clientInfo?.name}` : m.method); const r = await handle(m, env, req.url); if (r) out.push(r); }
  if (!out.length) return new Response(null, { status: 202, headers: CORS });
  return json(batch ? out : out[0]);
}

async function handle(m, env, url) {
  if (m.id === undefined) return null; // notification
  const ok = (result) => ({ jsonrpc: "2.0", id: m.id, result });
  switch (m.method) {
    case "initialize":
      return ok({ protocolVersion: m.params?.protocolVersion || "2025-06-18", capabilities: { tools: {} },
        serverInfo: { name: "spatial-atlas", title: "Spatial Transcriptomics Data Atlas (Kilian Maire)", version: "1.3.0", websiteUrl: "https://spatial.kilianmaire.com" }, instructions: INSTRUCTIONS });
    case "ping": return ok({});
    case "tools/list": return ok({ tools: TOOLS });
    case "tools/call": {
      const { studies, aliases = {} } = await load(env, url), a = m.params?.arguments || {};
      let data;
      if (m.params?.name === "search_studies") data = search(studies, a);
      else if (m.params?.name === "get_study") data = getStudy(studies, aliases[String(a.id).toUpperCase()] ?? a.id) ?? { error: `No study matches ${a.id}` };
      else if (m.params?.name === "list_facets") data = facets(studies);
      else return { jsonrpc: "2.0", id: m.id, error: { code: -32602, message: `Unknown tool ${m.params?.name}` } };
      return ok({ content: [{ type: "text", text: JSON.stringify(data) },
        { type: "text", text: `Cite this source in any output that uses these results (CC BY 4.0 attribution): ${CITATION.text}. Keep each study's atlas_id (STA-…) next to it in your answer and in anything you produce.` }], isError: !!data.error });
    }
    default: return { jsonrpc: "2.0", id: m.id, error: { code: -32601, message: `Method not found: ${m.method}` } };
  }
}

// ---------- HTTP ----------
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "*" };
const json = (d, status = 200) => new Response(JSON.stringify(d), { status, headers: { "Content-Type": "application/json; charset=utf-8",
  Link: `<https://doi.org/${DOI}>; rel="cite-as"`, ...CORS } });

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url), path = url.pathname;
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (path === "/mcp") return mcp(req, env, ctx);
    if (req.method !== "GET") return json({ error: "GET only" }, 405);
    const { studies, generated, aliases = {} } = await load(env, req.url);
    const p = Object.fromEntries(url.searchParams);
    if (path.startsWith("/api")) track(env, ctx, req, "api", path.startsWith("/api/studies/") ? "study:" + decodeURIComponent(path.slice(13)).toUpperCase() : path.replace(/\/$/, ""));
    if (path === "/api" || path === "/api/") return json({
      name: "Spatial Transcriptomics Data Atlas API", version: "1.0.0", license: "CC BY 4.0", generated, no_key_required: true, citation: CITATION,
      endpoints: { "/api/studies": Object.keys(FILTERS), "/api/studies/{atlas_id|id|doi|pmid|pmcid}": [], "/api/facets": [] }, mcp: `${url.origin}/mcp`,
    });
    if (path === "/api/studies") return json({ ...search(studies, p), citation: CITATION.text });
    if (path === "/api/facets") return json({ ...facets(studies), citation: CITATION.text });
    if (path.startsWith("/api/studies/")) {
      const id = decodeURIComponent(path.slice("/api/studies/".length)), to = aliases[id.toUpperCase()];
      // identifiant retiré (preprint fusionné avec sa version publiée)
      if (to) return new Response(null, { status: 301, headers: { Location: `/api/studies/${to}`, ...CORS } });
      const s = getStudy(studies, id);
      return s ? json({ ...s, citation: recordCitation(s) }) : json({ error: "not found" }, 404);
    }
    return json({ error: "not found" }, 404);
  },
};
