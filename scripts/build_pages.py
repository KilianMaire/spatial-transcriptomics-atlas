"""Pages statiques pour les moteurs de recherche, à partir de site/data/atlas.json.
Usage : /usr/bin/python3 -I scripts/build_pages.py     (après export_site.py, avant `npx wrangler deploy`)
Écrit site/tissue/<tissu>.html, site/platform/<plateforme>.html, site/study/<étude>.html (études avec données spatiales
déposées, brutes ou traitées), site/sitemap.xml, et le bloc « Browse » de site/index.html (entre les repères BROWSE).
Les dossiers tissue/, platform/ et study/ sont effacés puis réécrits."""
import html
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guides  # noqa: E402

SITE = Path(__file__).resolve().parent.parent / "site"
URL = "https://spatial.kilianmaire.com"
NAME = "Spatial Transcriptomics Data Atlas"
STATUS = {"raw": "Raw data", "processed": "Processed only", "controlled": "Controlled access", "on_request": "On request",
          "not_deposited": "Not deposited", "unclear": "Unclear", "public_reuse": "Re-analysis only", "not_used": "Mention only"}
TISSUE = {"head_neck": "Head and neck", "embryo_whole": "Whole embryo", "multi_organ": "Multi-organ"}
MIN_TISSUE, MIN_PLATFORM, MIN_COMBO = 5, 10, 15
e = html.escape


def slug(s): return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
def pretty(v): return TISSUE.get(v) or (str(v).replace("_", " ").capitalize() if v else "")
def tissues(r): return [t for t in (r["tia"] or [r["ti"]]) if t and t not in ("none", "other")]
def platforms(r): return [p for p in r["pl"] if not p.startswith("autre:")]
def dep_tissues(r): return r.get("dti") or tissues(r)
def dep_platforms(r): return r.get("dpl") or platforms(r)
def n(x): return f"{x:,}"


def link(l):
    """Même règle que link() de app.js."""
    repo, acc, url, kind, verified = l
    href = url
    if not href and acc:
        if re.fullmatch(r"GSE\d+", acc, re.I): href = f"https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={acc}"
        elif acc.startswith("10."): href = f"https://doi.org/{acc}"
        elif re.fullmatch(r"E-[A-Z]{4}-\d+", acc): href = f"https://www.ebi.ac.uk/biostudies/arrayexpress/studies/{acc}"
        elif re.fullmatch(r"PRJ[A-Z]{2}\d+", acc): href = f"https://www.ncbi.nlm.nih.gov/bioproject/{acc}"
    k = {"spatial_raw": "spatial raw", "spatial_processed": "spatial processed", "scrna": "scRNA"}.get(kind, "") + ("" if verified else " · unverified")
    label = f'{e(acc or repo or "link")}<span class="k">{e(k)}</span>'
    return f'<a href="{e(href)}" rel="noopener">{label}</a>' if href and re.match(r"https?://", href) else f"<span>{label}</span>"


PERSON = {"@type": "Person", "name": "Kilian Maire", "url": "https://kilianmaire.com"}
NAV = '<p class="crumb"><a href="/"><img class="logo" src="/icon-512.png" alt="" width="20" height="20">' + NAME + '</a> · <a href="/guides/">Guides</a> · <a href="/#api">API &amp; MCP</a></p>'


def ld(*items):
    return "".join('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", **i}, ensure_ascii=False).replace("</", "<\\/") + "</script>\n" for i in items)


def breadcrumbs(*steps):
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": name, "item": f"{URL}/{path}"}
                                                          for i, (name, path) in enumerate([(NAME, "")] + list(steps), 1)]}


def page(path, title, desc, body, gen, data=""):
    canon = f"{URL}/{path}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME}">
<meta property="og:url" content="{canon}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta name="author" content="Kilian Maire">
<meta property="og:image" content="{URL}/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/icon-512.png" type="image/png" sizes="512x512">
<link rel="stylesheet" href="/style.css">
{data}
</head>
<body>
<header class="top"><div class="wrap">
{NAV}
{body}
<footer class="wrap foot">
  <p>Built by <a href="https://kilianmaire.com"><strong>Kilian Maire</strong></a>. Studies were found in Europe PMC full text and NCBI GEO, then each paper was read by a language-model agent, which recorded the tissue, platform and samples and checked the repositories for deposited spatial data.</p>
  <p><strong>Verify before use.</strong> "Raw" means instrument-level spatial files were seen in the repository; "processed" means only matrices or objects (h5ad, RDS). Snapshot: {gen}. Annotations licensed CC BY 4.0, KIMA Holding.</p>
  <p class="legal-links"><a href="/mentions-legales.html">Mentions légales (FR)</a> · <a href="/cgu.html">Conditions d'utilisation (FR)</a> · <a href="/confidentialite.html">Confidentialité (FR)</a> · <a href="/cookies.html">Cookies (FR)</a></p>
</footer>
</body>
</html>
"""


def chips(counter, folder, known):
    return '<p class="chips">' + "".join((f'<a href="/{folder}/{slug(k)}">' if k in known else "<span>") + f"{e(pretty(k) if folder == 'tissue' else k)} <b>{n(v)}</b>" + ("</a>" if k in known else "</span>")
                                         for k, v in counter.most_common(24)) + "</p>"


def item(r):
    sp = [l for l in r["l"] if str(l[3]).startswith("spatial")]
    return (f'<li><a class="ttl" href="/study/{slug(r["k"])}">{e(r["t"])}</a>'
            f'<div class="meta">{e(r["j"] or "")}{" · " + str(r["y"]) if r["y"] else ""}{" · preprint" if r["pre"] else ""} · {e(", ".join(r["pl"]) or r["mp"] or "")}'
            f' · {e(", ".join(r["sp"]))} · <span class="badge b-{r["s"]}">{STATUS[r["s"]]}</span></div>'
            + (f'<div class="dl">{"".join(link(l) for l in sp)}</div>' if sp else "") + "</li>")


def facts(have):
    """Phrases propres à la sélection, calculées sur les études avec données déposées."""
    if not have: return ""
    repos = Counter(x for r in have for x in {l[0] for l in r["l"] if str(l[3]).startswith("spatial") and l[0]})
    prep = Counter(r["prep"] for r in have if r["prep"])
    out = []
    if repos: out.append("Most frequent repositories: " + ", ".join(f"{e(k)} ({n(v)})" for k, v in repos.most_common(3)) + ".")
    ffpe = prep["FFPE"] + prep["both"]
    if prep: out.append(f"{n(ffpe)} of {n(sum(prep.values()))} studies with a reported preparation include FFPE material.")
    recent = sum((r["y"] or 0) >= 2025 for r in have)
    out.append(f"{n(recent)} were published in 2025 or later.")
    return "<p>" + " ".join(out) + "</p>"


def combo(plat, tis, rows, gen):
    """Page « jeux de données <plateforme> <tissu> »."""
    have = sorted((r for r in rows if r["s"] in ("raw", "processed")), key=lambda r: -(r["y"] or 0))
    raw = sum(r["s"] == "raw" for r in have)
    t = pretty(tis).lower()
    path = f"datasets/{slug(plat)}-{slug(tis)}"
    h1 = f"{plat} {t} spatial transcriptomics datasets"
    desc = f"{n(len(have))} public {plat} spatial transcriptomics datasets on {t} ({n(raw)} with raw data), with direct download links and atlas IDs."
    body = f"""<h1>{e(h1)}</h1>
<p class="lede">{n(len(have))} published studies profiled {e(t)} with {e(plat)} and deposited spatial data: {n(raw)} with raw instrument files, {n(len(have) - raw)} with processed matrices or objects only.</p>
</div></header>
<main class="wrap page">
{facts(have)}
<p><a class="btn" href="/tissue/{slug(tis)}">All {e(t)} studies</a> <a class="btn" href="/platform/{slug(plat)}">All {e(plat)} studies</a> <a class="btn" href="/api/studies?tissue={quote(tis)}&amp;platform={quote(plat)}&amp;status=raw,processed">JSON (API)</a></p>
<ul class="items">
{chr(10).join(item(r) for r in have)}
</ul>
</main>"""
    data = ld(breadcrumbs((f"{pretty(tis)} studies", f"tissue/{slug(tis)}"), (h1, path)),
              {"@type": "Dataset", "name": h1, "description": desc, "url": f"{URL}/{path}", "license": "https://creativecommons.org/licenses/by/4.0/",
               "creator": PERSON, "dateModified": gen, "isPartOf": f"{URL}/"})
    return page(path, f"{h1} | Atlas", desc, body, gen, data)


def listing(kind, key, label, rows, other, other_folder, known, gen, extra=""):
    """Page d'un tissu ou d'une plateforme : chiffres, répartition, études avec données déposées."""
    rows = [r for r in rows if r["s"] != "not_used"]
    have = sorted((r for r in rows if r["s"] in ("raw", "processed") and key in (dep_tissues(r) if kind == "tissue" else dep_platforms(r))), key=lambda r: -(r["y"] or 0))
    raw = sum(r["s"] == "raw" for r in have)
    what = f"{label} spatial transcriptomics" if kind == "tissue" else f"{label} spatial transcriptomics"
    h1 = f"{label} spatial transcriptomics datasets" if kind == "tissue" else f"{label} datasets and studies"
    desc = (f"{n(len(rows))} published {what} studies, {n(len(have))} with spatial data you can download ({n(raw)} raw, {n(len(have) - raw)} processed). "
            f"Direct links to GEO, Zenodo and other repositories, by {'platform' if kind == 'tissue' else 'tissue'} and species.")
    hashkey = "ti" if kind == "tissue" else "pl"
    body = f"""<h1>{e(h1)}</h1>
<p class="lede">{n(len(rows))} published studies in the atlas use spatial transcriptomics {'on ' + e(label.lower()) if kind == 'tissue' else 'with ' + e(label)}. {n(len(have))} of them deposited spatial data that can be downloaded: {n(raw)} with raw instrument files and {n(len(have) - raw)} with processed matrices or objects only.</p>
</div></header>
<main class="wrap page">
<h2>{'Platforms' if kind == 'tissue' else 'Tissues'}</h2>
{chips(other, other_folder, known)}
<h2>Species</h2>
<p class="chips">{"".join(f"<span>{e(k.capitalize())} <b>{n(v)}</b></span>" for k, v in Counter(s for r in rows for s in r["sp"]).most_common(10))}</p>
{facts(have)}
{extra}
<p><a class="btn" href="/#{hashkey}={quote(key)}">Open in the interactive atlas</a> <a class="btn" href="/api/studies?{'tissue' if kind == 'tissue' else 'platform'}={quote(key)}&amp;status=raw,processed">Same list as JSON (API)</a></p>
<h2>Studies with downloadable spatial data ({n(len(have))})</h2>
<ul class="items">
{chr(10).join(item(r) for r in have)}
</ul>
</main>"""
    path = f"{kind}/{slug(key)}"
    data = ld(breadcrumbs((h1, path)), {"@type": "Dataset", "name": h1, "description": desc, "url": f"{URL}/{path}",
                                        "license": "https://creativecommons.org/licenses/by/4.0/", "creator": PERSON, "dateModified": gen, "isPartOf": f"{URL}/"})
    return page(path, f"{h1} | {NAME}", desc, body, gen, data)


def study(r, tis, pls, gen, related=()):
    sp = [l for l in r["l"] if str(l[3]).startswith("spatial")]
    oth = [l for l in r["l"] if not str(l[3]).startswith("spatial")]
    dd = lambda k, v: f"<div><dt>{k}</dt><dd>{e(str(v))}</dd></div>" if v else ""
    paper = "".join(f'<a href="{h}" rel="noopener">{t}</a>' for t, h in (("DOI", r["doi"] and f"https://doi.org/{r['doi']}"), ("PubMed", r["pmid"] and f"https://pubmed.ncbi.nlm.nih.gov/{r['pmid']}/"),
                                                                           ("PMC full text", r["pmc"] and f"https://pmc.ncbi.nlm.nih.gov/articles/{r['pmc']}/")) if h)
    plat, tiss = ", ".join(r["pl"]) or r["mp"] or "Spatial transcriptomics", ", ".join(pretty(t).lower() for t in tissues(r)) or pretty(r["ti"]).lower()
    acc = ", ".join(f"{l[0]} {l[1]}".strip() for l in sp[:3] if l[1] or l[0])
    desc = f"{plat} spatial transcriptomics of {', '.join(r['sp'])} {tiss}. {STATUS[r['s']]} available" + (f": {acc}" if acc else "") + f". {r['td'] or ''}"
    cr = " · ".join([f'<a href="/tissue/{slug(t)}">{e(pretty(t))}</a>' for t in tissues(r) if t in tis] + [f'<a href="/platform/{slug(p)}">{e(p)}</a>' for p in platforms(r) if p in pls])
    body = f"""<h1>{e(r["t"])}</h1>
<p class="lede">{e(r["j"] or "")}{" · " + str(r["y"]) if r["y"] else ""}{" · preprint" if r["pre"] else ""} · <span class="badge b-{r["s"]}">{STATUS[r["s"]]}</span>{' <span class="low">low confidence</span>' if r["cf"] == "low" else ""}</p>
<p class="crumb">{cr}</p>
</div></header>
<main class="wrap page">
<dl class="detail">
{f'<div class="wide"><dt>Spatial data</dt><dd class="dl">{"".join(map(link, sp))}</dd></div>' if sp else ""}
{f'<div class="wide"><dt>Other deposits</dt><dd class="dl">{"".join(map(link, oth))}</dd></div>' if oth else ""}
<div class="wide"><dt>Paper</dt><dd class="dl">{paper or "–"}</dd></div>
<div class="wide"><dt>Atlas ID</dt><dd><code>{r["id"]}</code> · cite as: Spatial Transcriptomics Data Atlas, record {r["id"]}, https://doi.org/10.5281/zenodo.24391974</dd></div>
{dd("Tissue detail", r["td"])}{dd("Disease", r["dd"])}{dd("Condition", pretty(r["c"]))}{dd("Species", ", ".join(s.capitalize() for s in r["sp"]))}
{dd("Platforms", ", ".join(r["pl"]))}{dd("Resolution", pretty(r["res"]))}{dd("Panel", r["pan"])}{dd("Sections", r["ns"])}
{dd("Sample type", pretty(r["st"]))}{dd("Preparation", {"FFPE": "FFPE", "both": "FFPE and frozen"}.get(r["prep"]) or pretty(r["prep"]))}{dd("Other assays", r["op"])}{dd("All tissues", ", ".join(pretty(t) for t in r["tia"]))}
{f'<div class="wide"><dt>Re-used datasets</dt><dd>{e(r["ru"])}</dd></div>' if r["ru"] else ""}
{f'<div class="wide"><dt>Curation note</dt><dd>{e(r["no"])}</dd></div>' if r["no"] else ""}
</dl>
<p><a class="btn" href="/#q={quote(r['doi'] or r['pmid'] or r['t'][:60])}">Open in the interactive atlas</a> <a class="btn" href="/api/studies/{quote(r['k'], safe='')}">This record as JSON (API)</a></p>
{'<h2>Related studies with data</h2><ul class="items">' + "".join(item(x) for x in related) + "</ul>" if related else ""}
</main>"""
    path = f"study/{slug(r['k'])}"
    art = {"@type": "ScholarlyArticle", "headline": r["t"][:250], "name": r["t"]}
    if r["doi"]: art["identifier"], art["sameAs"] = f"doi:{r['doi']}", f"https://doi.org/{r['doi']}"
    if r["j"]: art["isPartOf"] = {"@type": "Periodical", "name": r["j"]}
    if r["y"]: art["datePublished"] = str(r["y"])
    data = ld(breadcrumbs((r["t"][:100], path)), {"@type": "WebPage", "url": f"{URL}/{path}", "name": r["t"], "about": art})
    return page(path, f"{r['t'][:110]} | {NAME}", desc[:300], body, gen, data)


CSS = """
/* pages statiques (scripts/build_pages.py) */
.crumb { margin: 0 0 8px; font-size: 13px; color: var(--muted); }
.page { padding-top: 8px; padding-bottom: 30px; max-width: 1040px; }
.page h2, .browse h2 { font-size: 16px; margin: 22px 0 8px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0; }
.chips a, .chips span { border: 1px solid var(--line); border-radius: 999px; padding: 3px 10px; font-size: 12.5px; text-decoration: none; background: var(--panel); }
.chips a:hover { border-color: var(--accent); background: var(--accent-soft); }
.chips b { color: var(--muted); font-weight: 500; }
.btn { display: inline-block; margin: 14px 8px 0 0; padding: 7px 12px; border: 1px solid var(--accent); border-radius: 7px; text-decoration: none; }
.items { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.items li { background: var(--panel); border: 1px solid var(--line); border-radius: 9px; padding: 10px 14px; }
.items .ttl { text-decoration: none; color: var(--ink); }
.items .ttl:hover { color: var(--accent); }
.browse { padding-bottom: 20px; }
"""


def unpublished(gen):
    """Page des jeux de données sans publication (site/data/datasets.json), catégorie à part des études."""
    f = SITE / "data/datasets.json"
    if not f.exists(): return []
    D = json.loads(f.read_text())["datasets"]
    path, h1 = "unpublished-datasets", "Spatial transcriptomics datasets without a publication"
    desc = f"{n(len(D))} public spatial transcriptomics datasets with no associated paper, checked at their source repository."
    demo = sum(bool(d.get("demo_10x")) for d in D)
    def li(d):
        meta = " · ".join(x for x in (", ".join(d["platforms"]), ", ".join(s.capitalize() for s in d["species"]), pretty(d.get("tissue")), pretty(d.get("condition")),
                                      "vendor demonstration" if d.get("demo_10x") else "", d.get("license") or "") if x)
        return (f'<li><a class="ttl" href="{e(d["url"])}" rel="noopener">{e(d.get("title") or d["id"])}</a><div>{e(d.get("description") or "")}</div>'
                f'<div class="meta">{e(d["id"])} · {e(meta)} · { {"raw": "Raw data", "processed": "Processed only"}.get(d.get("spatial_files"), "Files not checked") }</div></li>')
    body = f"""<h1>{h1}</h1>
<p class="lede">{n(len(D))} public datasets for which no article was found. {"Including " + n(demo) + " vendor demonstration datasets. " if demo else ""}They are listed apart from the <a href="/">studies of the atlas</a> and are not counted in them. Snapshot {gen}.</p>
</div></header>
<main class="wrap page">
<p><a class="btn" href="/data/datasets.json">Download as JSON</a></p>
<ul class="items">
{chr(10).join(li(d) for d in sorted(D, key=lambda d: (d.get("tissue") or "", d["id"])))}
</ul>
</main>"""
    data = ld(breadcrumbs((h1, path)), {"@type": "Dataset", "name": h1, "description": desc, "url": f"{URL}/{path}",
                                        "license": "https://creativecommons.org/licenses/by/4.0/", "creator": PERSON, "dateModified": gen})
    (SITE / f"{path}.html").write_text(page(path, f"{h1} | Atlas", desc, body, gen, data))
    ix = (SITE / "index.html").read_text()
    if f'href="/{path}"' not in ix:
        a = '<a href="/guides/spatial-transcriptomics-mcp">MCP server for AI assistants</a>'
        assert ix.count(a) == 1
        (SITE / "index.html").write_text(ix.replace(a, a + f' · <a href="/{path}">Datasets without a publication</a>'))
    return [path]


def main():
    d = json.loads((SITE / "data/atlas.json").read_text())
    S, gen = d["studies"], d["generated"]
    assert len({slug(r["k"]) for r in S}) == len(S)
    ct, cp = Counter(t for r in S for t in tissues(r)), Counter(p for r in S for p in platforms(r))
    tis, pls = {t for t, v in ct.items() if v >= MIN_TISSUE}, {p for p, v in cp.items() if v >= MIN_PLATFORM}
    assert len({slug(p) for p in pls}) == len(pls)
    for f in ("tissue", "platform", "study", "datasets", "guides"):
        if (SITE / f).exists(): shutil.rmtree(SITE / f)
        (SITE / f).mkdir()
    paths = []
    combos = {}
    for r in S:
        if r["s"] in ("raw", "processed"):
            for p in dep_platforms(r):
                for t in dep_tissues(r):
                    if p in pls and t in tis and t != "multi_organ": combos.setdefault((p, t), []).append(r)
    combos = {k: v for k, v in sorted(combos.items(), key=lambda kv: -len(kv[1])) if len(v) >= MIN_COMBO}
    for (p, t), rows in combos.items():
        (SITE / "datasets" / f"{slug(p)}-{slug(t)}.html").write_text(combo(p, t, rows, gen))
        paths.append(f"datasets/{slug(p)}-{slug(t)}")

    def links_to(pick):
        a = "".join(f'<a href="/datasets/{slug(p)}-{slug(t)}">{e(p)} {e(pretty(t).lower())} <b>{n(len(v))}</b></a>' for (p, t), v in combos.items() if pick(p, t))
        return f'<h2>Datasets by platform and tissue</h2>\n<p class="chips">{a}</p>' if a else ""

    for t in sorted(tis, key=lambda t: -ct[t]):
        rows = [r for r in S if t in tissues(r)]
        (SITE / "tissue" / f"{slug(t)}.html").write_text(listing("tissue", t, pretty(t), rows, Counter(p for r in rows for p in platforms(r)), "platform", pls, gen, links_to(lambda p, x: x == t)))
        paths.append(f"tissue/{slug(t)}")
    for p in sorted(pls, key=lambda p: -cp[p]):
        rows = [r for r in S if p in r["pl"]]
        (SITE / "platform" / f"{slug(p)}.html").write_text(listing("platform", p, p, rows, Counter(t for r in rows for t in tissues(r)), "tissue", tis, gen, links_to(lambda x, t: x == p)))
        paths.append(f"platform/{slug(p)}")
    groups = {}
    have = sorted((r for r in S if r["s"] in ("raw", "processed")), key=lambda r: (-(r["y"] or 0), r["k"]))
    for r in have: groups.setdefault((r["mp"], r["ti"]), []).append(r)
    for r in S:
        if r["s"] in ("raw", "processed"):
            g = groups[(r["mp"], r["ti"])]
            i = g.index(r)
            rel = [x for x in (g[i + 1:] + g[:i]) if x is not r][:5]
            (SITE / "study" / f"{slug(r['k'])}.html").write_text(study(r, tis, pls, gen, rel))
            paths.append(f"study/{slug(r['k'])}")
    paths += unpublished(gen)
    paths += guides.build(S, gen, page, ld, breadcrumbs, PERSON, len(combos))
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{URL}/{p}</loc><lastmod>{gen}</lastmod></url>\n" for p in [""] + paths) + "</urlset>\n")
    browse = ('<!-- BROWSE:start -->\n<section class="wrap browse" id="browse">\n  <h2>Browse by tissue</h2>\n  ' + chips(Counter({t: ct[t] for t in tis}), "tissue", tis)
              + '\n  <h2>Browse by platform</h2>\n  ' + chips(Counter({p: cp[p] for p in pls}), "platform", pls) + "\n</section>\n<!-- BROWSE:end -->")
    ix = (SITE / "index.html").read_text()
    if "<!-- BROWSE:start -->" in ix: ix = re.sub(r"<!-- BROWSE:start -->.*?<!-- BROWSE:end -->", lambda m: browse, ix, flags=re.S)
    else:
        a = '<section class="wrap api" id="api">'
        assert ix.count(a) == 1
        ix = ix.replace(a, browse + "\n\n" + a)
    (SITE / "index.html").write_text(ix)
    css = (SITE / "style.css").read_text()
    if "pages statiques" not in css: (SITE / "style.css").write_text(css.rstrip("\n") + "\n" + CSS)
    print(len(tis), "tissus,", len(pls), "plateformes,", sum(p.startswith("study/") for p in paths), "études ;", len(paths) + 1, "adresses dans le sitemap")


if __name__ == "__main__":
    main()
