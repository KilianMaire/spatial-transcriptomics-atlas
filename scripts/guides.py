"""Guides (site/guides/) et llms.txt, appelés par build_pages.py.
Les chiffres sont calculés depuis atlas.json à chaque construction. Les faits extérieurs portent leur source
(vérifiés le 2026-12-28) : les revérifier avant de changer CHECKED."""
import html
from collections import Counter
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
URL = "https://spatial.kilianmaire.com"
CHECKED = "December 2026"
PUBLISHED = "2026-12-28"
CITE = "Maire, K. (2026). Spatial Transcriptomics Data Atlas [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24391974"
PLATFORMS = ["Visium", "Visium HD", "Xenium", "GeoMx", "CosMx", "MERFISH", "Stereo-seq", "Slide-seq"]
e = html.escape


def a(url, text): return f'<a href="{url}" rel="noopener">{text}</a>'
def doi(d, text): return a(f"https://doi.org/{d}", text)
def pct(x, y): return f"{100 * x / y:.0f}%" if y else "0%"
def n(x): return f"{x:,}"
def pretty(t): return {"head_neck": "Head and neck", "embryo_whole": "Whole embryo"}.get(t, t.replace("_", " ").capitalize())


def table(head, rows):
    return ('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


def stats(S):
    own = [s for s in S if s["s"] not in ("public_reuse", "not_used")]
    have = [s for s in own if s["s"] in ("raw", "processed")]
    st = {"all": len(S), "own": len(own), "have": len(have), "raw": sum(s["s"] == "raw" for s in have),
          "reuse": sum(s["s"] == "public_reuse" for s in S), "mention": sum(s["s"] == "not_used" for s in S)}
    st["plat"] = [(p, sum(p in s["pl"] for s in own), sum(p in (s.get("dpl") or s["pl"]) for s in have)) for p in PLATFORMS]
    st["tissue"] = Counter(t for s in have for t in (s.get("dti") or s["tia"] or [s["ti"]]) if t and t not in ("none", "other", "multi_organ")).most_common(12)
    st["repo"] = Counter(x for s in have for x in {l[0] for l in s["l"] if str(l[3]).startswith("spatial") and l[0]}).most_common(8)
    st["status"] = Counter(s["s"] for s in own)
    prep = [s for s in own if s["prep"]]
    st["prep"], st["ffpe"] = len(prep), sum(s["prep"] in ("FFPE", "both") for s in prep)
    st["ffpe_plat"] = [(p, sum(p in s["pl"] and s["prep"] in ("FFPE", "both") for s in prep), sum(p in s["pl"] for s in prep)) for p in PLATFORMS]
    st["years"] = [(y, sum(s["y"] == y for s in own), sum(s["y"] == y for s in have)) for y in range(2019, 2027)]
    return st


# ---------- textes ----------
def what_is(st):
    return f"""
<p>Spatial transcriptomics measures which genes are expressed and where they are expressed inside a tissue section. Single-cell RNA sequencing dissociates the tissue and loses that position. Spatial methods keep it, so a cell's expression can be read next to its neighbours and its histology. Nature Methods named spatially resolved transcriptomics {doi("10.1038/s41592-020-01042-x", "Method of the Year 2020")}.</p>
<h2>The three families of methods</h2>
<ul>
<li><strong>Sequencing based.</strong> RNA is captured on a surface carrying spatial barcodes, then sequenced. The {doi("10.1126/science.aaf2403", "original Spatial Transcriptomics method (Ståhl et al., 2016)")} used printed barcoded spots. {doi("10.1126/science.aaw1219", "Slide-seq")} uses barcoded beads and {doi("10.1016/j.cell.2022.04.003", "Stereo-seq")} uses DNA nanoball arrays. Visium and Visium HD belong here.</li>
<li><strong>Imaging based.</strong> Transcripts are detected in place with fluorescent probes over repeated imaging rounds. {doi("10.1126/science.aaa6090", "MERFISH")} and {doi("10.1038/s41586-019-1049-y", "seqFISH+")} are the reference methods. Xenium, CosMx and MERSCOPE are commercial systems of this family.</li>
<li><strong>Region of interest.</strong> The user selects regions on the section and barcodes are released from them for sequencing, as in GeoMx DSP.</li>
</ul>
<h2>What it is used for</h2>
<p>The {n(st["own"])} studies in the atlas that generated their own spatial data cover, among those with downloadable data, {", ".join(pretty(t).lower() for t, _ in st["tissue"][:6])} and many other tissues. Typical questions are how a tumour and its immune cells are arranged, which cell types form a niche, how gene expression changes across the layers of an organ, and what a lesion looks like compared with the tissue next to it.</p>
<h2>Where to go next</h2>
<p>Compare the <a href="/guides/spatial-transcriptomics-platforms">platforms</a>, find <a href="/guides/spatial-transcriptomics-datasets">public datasets</a> to practise on, or pick <a href="/guides/spatial-transcriptomics-analysis-tools">analysis tools</a>.</p>
"""


def platforms(st):
    rows = [["Visium / Visium HD (10x Genomics)", "Sequencing", "55 µm spots; HD uses 2 × 2 µm squares", "Whole transcriptome probes (human, mouse)", "FFPE and frozen"],
            ["Xenium (10x Genomics)", "Imaging", "Subcellular", "Targeted; Prime 5K is about 5,000 genes", "FFPE and fresh frozen"],
            ["CosMx SMI (Bruker)", "Imaging", "Single cell to subcellular", "Up to whole transcriptome (more than 18,000 human targets)", "FFPE and fresh frozen"],
            ["GeoMx DSP (Bruker)", "Region of interest", "Chosen regions", "Whole transcriptome (18,000+ human protein coding genes)", "FFPE and fresh frozen"],
            ["MERSCOPE (Vizgen, MERFISH)", "Imaging", "Subcellular", "Up to 1,000 genes", "FFPE and fresh frozen"],
            ["Stereo-seq (STOmics)", "Sequencing", "500 nm spacing", "Whole transcriptome", "Fresh frozen; FFPE with the OMNI solution"]]
    share = [[f'<a href="/platform/{p.lower().replace(" ", "-")}">{p}</a>', n(o), n(h), pct(h, o)] for p, o, h in st["plat"] if o]
    return f"""
<p>This table compares the spatial transcriptomics platforms most often seen in the literature. Specifications come from vendor documents and were checked in {CHECKED}; vendors change them often, so confirm before buying.</p>
{table(["Platform", "Family", "Resolution", "Genes", "Sample types"], rows)}
<p>Sources: {a("https://cdn.10xgenomics.com/image/upload/v1722285090/support/documents/CG000686_VisiumHDSpatialGeneExpressionPerformance_TechnicalNote_RevA.pdf", "Visium HD technical note")}, {a("https://cdn.10xgenomics.com/image/upload/v1775667719/support-documents/CG001679_VisiumHD_GeneExpression_2.0_UG_Rev_A.pdf", "Visium HD user guide")}, {a("https://cdn.10xgenomics.com/image/upload/v1754601291/support-documents/CG000775_Prime5K_DataHighlightsTN_RevB.pdf", "Xenium Prime 5K note")}, {a("https://brukerspatialbiology.com/products/cosmx-spatial-molecular-imager/assays/whole-transcriptome-panel/", "CosMx whole transcriptome panel")}, {a("https://brukerspatialbiology.com/products/geomx-digital-spatial-profiler/geomx-rna-assays/geomx-human-whole-transcriptome-atlas/", "GeoMx human WTA")}, {a("https://vizgen.com/merscope-ultra/", "MERSCOPE Ultra")}, {a("https://en.stomics.tech/cn", "STOmics")}.</p>
<h2>New in 2026</h2>
<ul>
<li>10x Genomics announced {a("https://www.prnewswire.com/news-releases/10x-genomics-introduces-atera-a-new-platform-to-redefine-how-biology-is-measured-and-understood-302746542.html", "Atera")}, an in situ whole transcriptome platform, with {a("https://www.prnewswire.com/news-releases/10x-genomics-begins-global-shipments-of-atera-putting-unprecedented-spatial-biology-capabilities-in-researchers-hands-302892198.html", "shipments from September 2026")}.</li>
<li>Illumina announced {a("https://www.illumina.com/company/news-center/press-releases/2026/582e652d-8a03-475c-87da-db84a18b0b1a.html", "StrataMap")}, a sequencing based whole transcriptome assay for fresh frozen tissue.</li>
</ul>
<h2>Which platforms have public data</h2>
<p>Counts below are studies in this atlas that generated their own data with each platform, and how many of them deposited spatial data that can be downloaded. A study using two platforms is counted in both. These shares describe the studies read into the atlas, not the whole field: papers that cite a data accession were all read, many of the others were not, so the true share of studies with public data is lower.</p>
{table(["Platform", "Studies", "With downloadable data", "Share"], share)}
<h2>How to choose</h2>
<ul>
<li>Discovery across all genes on many samples: a sequencing based assay.</li>
<li>Single cell position of a known gene set: an imaging platform with a suitable panel.</li>
<li>Specific structures across many archival blocks: a region of interest approach.</li>
<li>Before ordering, open a few public datasets of your tissue on the candidate platform and check transcripts per cell or per spot.</li>
</ul>
"""


def datasets(st):
    repos = [[e(r), n(v)] for r, v in st["repo"]]
    tis = [[f'<a href="/tissue/{t.replace("_", "-")}">{pretty(t)}</a>', n(v)] for t, v in st["tissue"]]
    return f"""
<p>{n(st["have"])} studies in this atlas deposited their own spatial transcriptomics data, {n(st["raw"])} of them with raw instrument level files. This page explains how to find the one you need and download it.</p>
<h2>Search the atlas</h2>
<ol>
<li>Open the <a href="/">interactive atlas</a> and filter by tissue, platform, species and condition.</li>
<li>Keep "Raw data" and "Processed only" under data availability.</li>
<li>Follow the repository link of each study, or export the list as CSV.</li>
</ol>
<p>The same filters work in the <a href="/#api">API</a>: <code>/api/studies?tissue=lung&amp;platform=Xenium&amp;status=raw,processed</code>.</p>
<h2>Where authors deposit spatial data</h2>
{table(["Repository", "Studies with data"], repos)}
<h2>Tissues with the most downloadable studies</h2>
{table(["Tissue", "Studies"], tis)}
<h2>Downloading from GEO</h2>
<p>A GEO series (GSE accession) lists supplementary files at the bottom of its page. Count matrices alone are not enough for spatial analysis: look for spot or cell coordinates, the tissue image and its scale factors, and for imaging platforms the transcript table.</p>
<h2>Other resources</h2>
<ul>
<li>{a("https://github.com/mahmoodlab/HEST", "HEST-1k")}: paired spatial transcriptomics and H&amp;E samples (gated access, CC BY-NC-SA 4.0).</li>
<li>{a("https://genomics.virus.kyoto-u.ac.jp/deepspacedb/", "DeepSpaceDB")}: interactive exploration of Visium and Xenium samples.</li>
<li>{a("https://db.genomics.cn/stomics/", "STOmicsDB")}: datasets with a focus on Stereo-seq.</li>
<li>{a("https://soar.fsm.northwestern.edu/", "SOAR")}: a uniformly processed spatial transcriptomics resource.</li>
<li>{a("https://cellxgene.cziscience.com/", "CELLxGENE Discover")}: mostly single cell, with some spatial collections.</li>
<li>{a("https://www.ncbi.nlm.nih.gov/geo/", "NCBI GEO")} and {a("https://zenodo.org/", "Zenodo")}: the general repositories.</li>
</ul>
"""


def tools(st):
    rows = [["Framework", a("https://satijalab.org/seurat/articles/spatial_vignette", "Seurat") + " (R)"],
            ["Framework", a("https://squidpy.scverse.org/en/stable/", "Squidpy") + " with " + a("https://scanpy.scverse.org/en/stable/", "Scanpy") + " (Python)"],
            ["Framework", a("https://giottosuite.com/", "Giotto Suite") + " (R)"],
            ["Data format", a("https://spatialdata.scverse.org/en/stable/", "SpatialData")],
            ["Cell type mapping", a("https://cell2location.readthedocs.io/en/latest/", "cell2location") + ", " + a("https://github.com/dmcable/spacexr", "RCTD (spacexr)") + ", " + a("https://tangram-sc.readthedocs.io/en/latest/", "Tangram")],
            ["Domains and clustering", a("https://bioconductor.org/packages/release/bioc/html/BayesSpace.html", "BayesSpace") + ", " + a("https://prabhakarlab.github.io/Banksy/", "BANKSY")],
            ["Cell segmentation (imaging data)", a("https://github.com/kharchenkolab/Baysor", "Baysor") + ", " + a("https://github.com/dcjones/proseg", "Proseg")],
            ["Cell communication", a("https://github.com/jinworks/CellChat", "CellChat") + ", " + a("https://commot.readthedocs.io/en/latest/", "COMMOT")],
            ["Images", a("https://qupath.readthedocs.io/en/stable/", "QuPath") + ", " + a("https://napari.org/stable/", "napari")]]
    return f"""
<p>A short map of the software used to analyse spatial transcriptomics data, by task. Links go to the official documentation.</p>
{table(["Task", "Tools"], rows)}
<h2>A usual order of work</h2>
<ol>
<li>Quality control per spot or cell, keeping an eye on the tissue image.</li>
<li>For imaging data, check segmentation before anything else: it decides which transcripts belong to which cell.</li>
<li>Normalise, then cluster or find spatial domains.</li>
<li>Map cell types from a matched single cell reference.</li>
<li>Test neighbourhoods and communication, with biological replicates as the unit of comparison.</li>
</ol>
<p>To practise, take a <a href="/guides/spatial-transcriptomics-datasets">public dataset</a> close to your own tissue and platform.</p>
"""


def ffpe(st):
    rows = [[p, n(f), n(t), pct(f, t)] for p, f, t in st["ffpe_plat"] if t]
    return f"""
<p>Most clinical archives are formalin fixed, paraffin embedded (FFPE). Among the {n(st["prep"])} atlas studies that report a sample preparation and generated their own data, {n(st["ffpe"])} ({pct(st["ffpe"], st["prep"])}) include FFPE material.</p>
<h2>FFPE use by platform</h2>
{table(["Platform", "Studies with FFPE", "Studies with a reported preparation", "Share"], rows)}
<h2>Vendor support</h2>
<p>Visium HD, Xenium, CosMx, GeoMx and MERSCOPE list FFPE among supported sample types, and Stereo-seq offers the OMNI solution for FFPE. See the sources on the <a href="/guides/spatial-transcriptomics-platforms">platform comparison</a>.</p>
<h2>Practical points</h2>
<ul>
<li>Test RNA quality on the block before committing a slide.</li>
<li>Probe based chemistry only sees what the panel or probe set covers.</li>
<li>Look for FFPE datasets of your tissue first: filter "Sample preparation" in the <a href="/">atlas</a>.</li>
</ul>
"""


def numbers(st):
    share = [[y, n(o), n(h), pct(h, o)] for y, o, h in st["years"] if o]
    plat = [[p, n(o)] for p, o, _ in sorted(st["plat"], key=lambda x: -x[1]) if o]
    s = st["status"]
    avail = [["Raw spatial files", n(s["raw"])], ["Processed only", n(s["processed"])], ["Controlled access", n(s["controlled"])],
             ["On request", n(s["on_request"])], ["Not deposited", n(s["not_deposited"])], ["Unclear", n(s["unclear"])]]
    return f"""
<p>Figures computed from {n(st["all"])} entries of the atlas. Of these, {n(st["own"])} are studies that generated their own spatial data, {n(st["reuse"])} re-analyse public data and {n(st["mention"])} only mention a platform.</p>
<h2>How often is the data available?</h2>
<p>Among the atlas studies with their own data, {pct(st["have"], st["own"])} have spatial files that can be downloaded. <strong>These shares describe the studies read into the atlas, not the whole field: papers that cite a data accession were all read, many of the others were not, so the true share of studies with public data is lower.</strong></p>
{table(["Availability", "Studies"], avail)}
<h2>By publication year</h2>
{table(["Year", "Studies with own data", "Downloadable", "Share"], share)}
<p>The corpus is built from Europe PMC full text and GEO, so it favours open access papers, and the latest year keeps filling.</p>
<h2>Most used platforms</h2>
{table(["Platform", "Studies"], plat)}
<h2>Method and limits</h2>
<p>Each paper was read by a language model agent that recorded platform, tissue, species and data deposit. Entries can be wrong: every record links to the paper and repository so you can check. You may reuse these figures with attribution (CC BY 4.0): {CITE}.</p>
"""


def mcp(st):
    return f"""
<p>The atlas has a public <strong>Model Context Protocol (MCP) server</strong>, so an AI assistant can search {n(st["all"])} spatial transcriptomics entries and answer with real studies, accessions and links instead of guessing. No account or key.</p>
<p>Server address (streamable HTTP): <code>{URL}/mcp</code></p>
<h2>Claude (web and desktop)</h2>
<p>Add a custom connector in the connector settings and paste the server address.</p>
<h2>Claude Code</h2>
<pre><code>claude mcp add --transport http spatial-atlas {URL}/mcp</code></pre>
<h2>Cursor, VS Code and other clients</h2>
<p>Add a remote MCP server with the address above. In a JSON configuration:</p>
<pre><code>{{"mcpServers": {{"spatial-atlas": {{"url": "{URL}/mcp"}}}}}}</code></pre>
<h2>Tools</h2>
<ul>
<li><code>search_studies</code>: filter by tissue, species, platform, resolution, condition, data status and year.</li>
<li><code>get_study</code>: full record by atlas ID, DOI, PMID or PMCID.</li>
<li><code>list_facets</code>: valid filter values with counts.</li>
</ul>
<h2>Questions to try</h2>
<ul>
<li>Which public Xenium datasets exist for human breast cancer, with raw files?</li>
<li>Find mouse brain Stereo-seq studies published since 2025 and list their accessions.</li>
<li>Compare how many lung studies used Visium HD and CosMx.</li>
</ul>
<p>Without MCP, the same data is in the REST API (<a href="/openapi.json">OpenAPI description</a>). Results are CC BY 4.0: keep the atlas IDs and cite {CITE}.</p>
"""


GUIDES = [
    ("what-is-spatial-transcriptomics", "What is spatial transcriptomics?", "Spatial transcriptomics explained: sequencing based, imaging based and region of interest methods, what they measure and where to find data.", what_is),
    ("spatial-transcriptomics-platforms", "Spatial transcriptomics platforms compared: Visium, Xenium, CosMx, MERSCOPE, GeoMx, Stereo-seq", "Resolution, gene coverage, sample types and public data for Visium HD, Xenium, CosMx, GeoMx, MERSCOPE and Stereo-seq.", platforms),
    ("spatial-transcriptomics-datasets", "Public spatial transcriptomics datasets: where to find and download them", "Find public Visium, Xenium, MERFISH, CosMx and Stereo-seq datasets by tissue, the repositories authors use and how to download them.", datasets),
    ("spatial-transcriptomics-analysis-tools", "Spatial transcriptomics analysis tools", "Software for spatial transcriptomics analysis by task: frameworks, cell type mapping, domains, segmentation and cell communication.", tools),
    ("ffpe-spatial-transcriptomics", "Spatial transcriptomics on FFPE tissue", "Which platforms are used on FFPE samples, how often, and where to find FFPE spatial transcriptomics datasets.", ffpe),
    ("spatial-transcriptomics-in-numbers", "Spatial transcriptomics in numbers: platforms, tissues and data availability", "Statistics from thousands of published spatial transcriptomics studies: platforms, years and how often the data is public.", numbers),
    ("spatial-transcriptomics-mcp", "Spatial transcriptomics MCP server for AI assistants", "Connect Claude, Cursor or any MCP client to a free spatial transcriptomics MCP server and search public datasets.", mcp),
]


def build(S, gen, page, ld, breadcrumbs, person, n_combos):
    st = stats(S)
    paths = []
    (SITE / "guides").mkdir(exist_ok=True)
    for slug, title, desc, body in GUIDES:
        path = f"guides/{slug}"
        others = "".join(f'<li><a class="ttl" href="/guides/{s}">{e(t)}</a></li>' for s, t, _, _ in GUIDES if s != slug)
        html_body = f"""<h1>{e(title)}</h1>
<p class="lede">By <a href="https://kilianmaire.com">Kilian Maire</a> · atlas data as of {gen}</p>
</div></header>
<main class="wrap page article">
{body(st)}
<h2>More guides</h2>
<ul class="items">{others}</ul>
</main>"""
        data = ld(breadcrumbs(("Guides", "guides/"), (title, path)),
                  {"@type": "TechArticle", "headline": title[:110], "description": desc, "url": f"{URL}/{path}", "image": f"{URL}/og.png",
                   "author": person, "datePublished": PUBLISHED, "dateModified": max(gen, PUBLISHED), "isPartOf": f"{URL}/"})
        (SITE / "guides" / f"{slug}.html").write_text(page(path, title, desc, html_body, gen, data))
        paths.append(path)
    title, desc = "Spatial transcriptomics guides", "Guides on spatial transcriptomics: platforms, public datasets, analysis tools, FFPE, statistics and AI access."
    items = "".join(f'<li><a class="ttl" href="/guides/{s}">{e(t)}</a><div class="meta">{e(d)}</div></li>' for s, t, d, _ in GUIDES)
    index = f'<h1>{title}</h1>\n<p class="lede">{desc}</p>\n</div></header>\n<main class="wrap page article">\n<ul class="items">{items}</ul>\n</main>'
    (SITE / "guides" / "index.html").write_text(page("guides/", title, desc, index, gen, ld(breadcrumbs(("Guides", "guides/")))))
    (SITE / "llms.txt").write_text(llms(st, gen))
    return ["guides/"] + paths


def llms(st, gen):
    return f"""# Spatial Transcriptomics Data Atlas

> Open catalogue of published spatial transcriptomics studies (Visium, Visium HD, Xenium, MERFISH, CosMx, GeoMx, Stereo-seq, Slide-seq and others), annotated by tissue, species, condition and platform, with links to the data the authors deposited. {n(st["all"])} entries, {n(st["have"])} studies with their own downloadable spatial data. Snapshot {gen}. By Kilian Maire. CC BY 4.0.

Citation (required by the licence): {CITE}
Every study has a permanent ID (STA-00000 format): keep it next to any study you mention.

## How it is built

Papers are found in Europe PMC (full text, preprints included), linked to their NCBI GEO series, pre-selected, then read one by one by AI agents, which record whether each study deposited its own spatial data and look up the accessions in repositories in the US, Europe, China and Japan (GEO, SRA, Zenodo, ArrayExpress, EGA, GSA, CNGB, DDBJ and others). Not every link could be checked. Updates are incremental.

## Access
- [MCP server]({URL}/mcp): streamable HTTP, no key. Tools search_studies, get_study, list_facets.
- [REST API]({URL}/api): no key. Filters: tissue, species, platform, resolution, condition, status, year_min, year_max, q.
- [OpenAPI description]({URL}/openapi.json)
- [Full data, JSON]({URL}/data/atlas.json)

## Guides
""" + "".join(f"- [{t}]({URL}/guides/{s}): {d}\n" for s, t, d, _ in GUIDES) + f"""
## Browse
- [Interactive atlas]({URL}/)
- [Sitemap]({URL}/sitemap.xml): pages per tissue, platform, platform and tissue, and study.
"""
