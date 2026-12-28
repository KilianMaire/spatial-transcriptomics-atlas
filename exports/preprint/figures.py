"""Recompute every count used in the manuscript and draw the four figures.

Usage (from the project root): /usr/bin/python3 exports/preprint/figures.py   (no -I: matplotlib is a user install)
Reads data/spatial.db (read-only), site/data/atlas.json, the agent batch files and the check outputs
(coverage.json, geo_check.csv, review/results.json). Writes numbers.json and fig1..fig4 (.png, .pdf).
"""
import collections as C, csv, glob, json, math, re, sqlite3
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path("exports/preprint")
db = sqlite3.connect("file:data/spatial.db?mode=ro", uri=True)
atlas = json.load(open("site/data/atlas.json"))
S = atlas["studies"]
PUB = ("raw", "processed")
used = [s for s in S if s["s"] != "not_used"]
own = [s for s in used if s["s"] != "public_reuse"]
public = [s for s in own if s["s"] in PUB]
added = {json.loads(l)["key"] for f in glob.glob("data/agents12/out/*.jsonl") for l in open(f) if l.strip()}
# journal articles read by the atlas pipeline, without the studies taken from a catalogue of public data
articles = [s for s in own if not s["pre"] and s["k"] not in added]

def nice(t): return "Head and neck" if t == "head_neck" else t.replace("_", " ").capitalize()

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * p, 1), round(100 * (c - h), 1), round(100 * (c + h), 1)]
def share(g):
    k = sum(s["s"] in PUB for s in g)
    return {"public": k, "n": len(g), "pct_ci": wilson(k, len(g))}
def dist(g):
    return dict(C.Counter(s["s"] for s in g))

papers = {k: (rev, pt, pre, pm) for k, rev, pt, pre, pm in
          db.execute("select key, is_review, pub_types, is_preprint, pmcid from papers")}
exc = re.compile("editorial|abstract|erratum|comment|correction|news", re.I)
primary = {k for k, v in papers.items() if not v[0] and not exc.search(v[1] or "")}
read = {k for k, in db.execute("select key from atlas_papers")}
named = {k for k, in db.execute("select distinct key from paper_platforms")}
links, verified = db.execute("select count(*), sum(verified=1) from atlas_data_links").fetchone()

N = {"release": atlas["generated"], "corpus": len(papers), "corpus_reviews": sum(v[0] or 0 for v in papers.values()),
     "corpus_preprints": sum(v[2] or 0 for v in papers.values()), "records": len(read), "studies": len(S),
     "used": len(used), "not_used": len(S) - len(used), "reuse_only": len(used) - len(own), "own": len(own),
     "public": len(public), "raw": sum(s["s"] == "raw" for s in own), "processed": sum(s["s"] == "processed" for s in own),
     "status_own": dist(own), "primary_naming_platform": len(primary & named),
     "primary_naming_platform_unread": len((primary & named) - read),
     "records_without_pmcid": sum(1 for k in read if not papers[k][3]),
     "preprint_used": sum(s["pre"] for s in used), "confidence": dict(C.Counter(s["cf"] for s in S)),
     "species_used": {k: sum(k in s["sp"] for s in used) for k in ("human", "mouse")},
     "platform_used": dict(C.Counter(p for s in used for p in set(s["pl"])).most_common(8)),
     "links_total": links, "links_verified": verified,
     "public_with_verified_link": sum(any(l[3].startswith("spatial") and l[4] for l in s["l"]) for s in public),
     "public_without_link": sum(not any(l[3].startswith("spatial") for l in s["l"]) for s in public),
     "public_all": share(own), "public_published": share(articles), "public_preprint": share([s for s in own if s["pre"]]),
     "public_by_confidence": {c: share([s for s in own if s["cf"] == c]) for c in ("high", "medium", "low")}}
repos = C.Counter()
for s in public:
    for r in {l[0].lower() for l in s["l"] if l[3].startswith("spatial") and l[0]}: repos[r] += 1
N["repositories_public"] = dict(repos.most_common(6))

years = list(range(2021, 2027))
N["articles_by_year"] = {y: {**share([s for s in articles if s["y"] == y]), "status": dist([s for s in articles if s["y"] == y])}
                         for y in years}
PLATFORMS = ["Visium", "Visium HD", "Xenium", "GeoMx", "CosMx", "MERFISH", "Stereo-seq", "Slide-seq"]
N["by_platform"] = {p: {**share([s for s in articles if s["mp"] == p]), "status": dist([s for s in articles if s["mp"] == p])}
                    for p in PLATFORMS}
species = {"Human only": [s for s in articles if s["sp"] == ["human"]], "Mouse only": [s for s in articles if s["sp"] == ["mouse"]]}
N["by_species"] = {k: {**share(g), "status": dist(g)} for k, g in species.items()}
top = [t for t, _ in C.Counter(s["ti"] for s in articles if s["ti"] not in ("none", "other", "multi_organ")).most_common(10)]
N["by_tissue"] = {t: {**share([s for s in articles if s["ti"] == t]), "status": dist([s for s in articles if s["ti"] == t])}
                  for t in top}

# Two independent readings of the same papers
def load(*dirs):
    out = {}
    for d in dirs:
        for f in sorted(glob.glob(f"data/{d}/out/batch_*.jsonl")):
            for line in open(f):
                if line.strip(): r = json.loads(line); out[r["key"]] = r
    return out
norm = lambda v: sorted(map(str, v)) if isinstance(v, list) else v
a, b = load("agents3"), load("agents4")
pairs = sorted(set(a) & set(b))
N["abstract_vs_full"] = {"n": len(pairs), "fields": {f: sum(norm(a[k].get(f)) == norm(b[k].get(f)) for k in pairs)
    for f in ("spatial_used_for_real", "main_platform", "species", "condition", "tissue", "own_spatial_data_deposited")}}
a, b = load("agents"), load("agents11_xenium")
pairs = sorted(set(a) & set(b))
both = [k for k in pairs if a[k].get("xenium_used_for_real") and b[k].get("spatial_used_for_real")]
N["two_full_readings"] = {"n": len(pairs), "both_used": len(both),
    "fields": {"tissue": [sum(a[k].get("tissue") == b[k].get("tissue") for k in pairs), len(pairs)],
               "species": [sum(norm(a[k].get("species")) == norm(b[k].get("species")) for k in pairs), len(pairs)],
               "condition": [sum(a[k].get("condition") == b[k].get("condition") for k in pairs), len(pairs)],
               "data_origin": [sum(a[k].get("xenium_data_origin") == b[k].get("spatial_data_origin") for k in both), len(both)],
               "deposition": [sum(a[k].get("own_xenium_data_deposited") == b[k].get("own_spatial_data_deposited") for k in both), len(both)]}}

N["coverage"] = json.load(open(OUT / "coverage.json"))
geo = list(csv.DictReader(open(OUT / "geo_check.csv")))
N["geo_check"] = {st: dict(C.Counter(r["verdict"] for r in geo if r["annotated_status"] == st)) for st in PUB}
rv = OUT / "review" / "results.json"
N["review"] = json.load(open(rv)) if rv.exists() else None
json.dump(N, open(OUT / "numbers.json", "w"), indent=1)

# ---- figures (174 mm wide: the text width of the PDF, so nothing is rescaled) ----
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, VIOLET, RED, GREY = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6a4ce2", "#ec4647", "#bdbdbd")
W = 174 / 25.4
plt.rcParams.update({"font.family": "Arial", "font.size": 7, "axes.titlesize": 7, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID, "pdf.fonttype": 42,
    "legend.fontsize": 6.5, "legend.frameon": False, "legend.handlelength": 1, "legend.handleheight": 1})
CATS = [("raw", "Raw", BLUE), ("processed", "Processed only", AQUA), ("controlled", "Controlled access", VIOLET),
        ("on_request", "On request", YELLOW), ("not_deposited", "Not deposited", RED), ("unclear", "Unclear", GREY)]

def clean(ax):
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    ax.tick_params(length=0, pad=2)
def letter(fig, ax, ch, dx=0.0, dy=0.008):
    bb = ax.get_position()
    fig.text(max(bb.x0 - dx, 0.004), bb.y1 + dy, ch, fontsize=9, fontweight="bold", va="bottom")
def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=300); fig.savefig(OUT / f"{name}.pdf"); plt.close(fig)
def stacked(ax, rows):
    """rows: (label, status counts); 100 % horizontal bars."""
    for i, (label, st) in enumerate(rows):
        y, n, left = len(rows) - 1 - i, sum(st.values()), 0
        for key, name, color in CATS:
            w = 100 * st.get(key, 0) / n
            ax.barh(y, w, left=left, height=0.72, color=color, edgecolor="white", lw=0.6, label=name if i == 0 else None)
            left += w
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{l} ({sum(s.values()):,})" for l, s in rows][::-1])
    ax.set_xlim(0, 100); ax.set_xlabel("Articles (%)"); clean(ax)

# Figure 1: how the atlas is built and what it holds
fig = plt.figure(figsize=(W, 4.3))
axa = fig.add_axes([0.02, 0.69, 0.965, 0.27]); axa.set_xlim(-0.3, 100.3); axa.set_ylim(0, 1); axa.axis("off")
boxes = ["Discovery\nEurope PMC full text\nGEO series linked\n" f"{N['corpus']:,} records",
         "Preselection\nplatform named or\nrepository cited",
         "Reading\npaper by paper\nby AI agents\n" f"{N['records']:,} papers",
         "Repository checks\naccessions looked up\nUS, Europe,\nChina, Japan",
         f"Atlas\n{N['studies']:,} studies\n{N['public']:,} with\ndownloadable data\nweb, API, MCP"]
for i, text in enumerate(boxes):
    x = i * 20.75
    axa.add_patch(plt.Rectangle((x, 0.2), 17, 0.72, fill=False, ec=INK, lw=0.7))
    axa.text(x + 8.5, 0.56, text, ha="center", va="center", fontsize=6.5, linespacing=1.3)
    if i < 4: axa.annotate("", xy=(x + 20.6, 0.56), xytext=(x + 17.2, 0.56), arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 0.8})
axa.text(50, 0.06, "Incremental updates: new papers enter at discovery", ha="center", va="center", fontsize=6.5)
axb = fig.add_axes([0.205, 0.095, 0.235, 0.55]); clean(axb)
steps = [("Records retrieved", N["corpus"]), ("Papers read", N["records"]), ("Studies", N["studies"]),
         ("Use spatial data", N["used"]), ("Own spatial data", N["own"]), ("Own data public", N["public"])]
for i, (label, n) in enumerate(steps):
    y = len(steps) - 1 - i
    axb.barh(y, n, color=BLUE, height=0.66); axb.text(n + 700, y, f"{n:,}", va="center", fontsize=6.5)
axb.set_yticks(range(len(steps))); axb.set_yticklabels([s[0] for s in steps][::-1])
axb.set_xlim(0, 52000); axb.set_xticks([]); axb.spines["bottom"].set_visible(False)
axc = fig.add_axes([0.545, 0.095, 0.44, 0.55]); clean(axc)
yrs = list(range(2019, 2027))
groups = [("Visium / HD", ("Visium", "Visium HD"), BLUE), ("Xenium", ("Xenium",), ORANGE), ("GeoMx", ("GeoMx",), AQUA),
          ("MERFISH", ("MERFISH",), YELLOW), ("Stereo-seq", ("Stereo-seq",), MAGENTA)]
named_mp = [m for _, ms, _ in groups for m in ms]
base = [0] * len(yrs)
for label, ms, color in groups + [("Other / unassigned", None, GREY)]:
    v = [sum(1 for s in used if s["y"] == y and (s["mp"] in ms if ms else s["mp"] not in named_mp)) for y in yrs]
    axc.bar(yrs, v, bottom=base, color=color, width=0.74, edgecolor="white", lw=0.5, label=label)
    base = [x + z for x, z in zip(base, v)]
N_year_used = dict(zip(yrs, base))
axc.set_xticks(yrs); axc.set_ylabel("Studies using spatial data")
axc.yaxis.grid(True, color=GRID, lw=0.5); axc.set_axisbelow(True); axc.legend(loc="upper left")
fig.text(0.004, 0.97, "a", fontsize=9, fontweight="bold")
fig.text(0.004, 0.665, "b", fontsize=9, fontweight="bold"); fig.text(0.47, 0.665, "c", fontsize=9, fontweight="bold")
save(fig, "fig1_atlas")

# Figure 2: what happens to the data (journal articles that generated data)
fig = plt.figure(figsize=(W, 4.9))
axa = fig.add_axes([0.13, 0.585, 0.34, 0.29])
stacked(axa, [(str(y), N["articles_by_year"][y]["status"]) for y in years])
axb = fig.add_axes([0.645, 0.585, 0.34, 0.29])
stacked(axb, [(p, N["by_platform"][p]["status"]) for p in PLATFORMS])
axc = fig.add_axes([0.13, 0.085, 0.34, 0.36])
stacked(axc, [(k, N["by_species"][k]["status"]) for k in species])
pos = axc.get_position(); axc.set_position([pos.x0, pos.y0 + 0.22, pos.width, 0.12])
axd = fig.add_axes([0.645, 0.085, 0.34, 0.36]); clean(axd)
order = sorted(top, key=lambda t: N["by_tissue"][t]["pct_ci"][0])
for i, t in enumerate(order):
    p, lo, hi = N["by_tissue"][t]["pct_ci"]
    axd.plot([lo, hi], [i, i], color=BLUE, lw=1.2); axd.plot(p, i, "o", color=BLUE, ms=3.6)
axd.set_yticks(range(len(order)))
axd.set_yticklabels([f"{nice(t)} ({N['by_tissue'][t]['n']:,})" for t in order])
axd.axvline(N["public_published"]["pct_ci"][0], color=MUTED, lw=0.6, ls=":")
axd.set_xlim(30, 92); axd.set_xlabel("Articles with public data (%)")
h_, l_ = axa.get_legend_handles_labels()
fig.legend(h_, l_, loc="upper center", ncol=6, bbox_to_anchor=(0.5, 0.995), columnspacing=1)
letter(fig, axa, "a", 0.125); letter(fig, axb, "b", 0.16); letter(fig, axc, "c", 0.125)
fig.text(0.49, axd.get_position().y1 + 0.008, "d", fontsize=9, fontweight="bold", va="bottom")
save(fig, "fig2_deposition")

# Figure 3: where public data exist (all studies with public author data)
fig = plt.figure(figsize=(W, 3.6))
tt = [t for t, _ in C.Counter(s["ti"] for s in used if s["ti"] not in ("none", "other", "multi_organ")).most_common(12)]
axa = fig.add_axes([0.13, 0.115, 0.26, 0.83]); clean(axa)
for i, t in enumerate(tt[::-1]):
    g = [s for s in used if s["ti"] == t]; left = 0
    for lab, color, keep in (("Public author data", BLUE, PUB), ("Author data not public", ORANGE,
            ("controlled", "on_request", "not_deposited", "unclear")), ("Reuse only", GREY, ("public_reuse",))):
        n = sum(s["s"] in keep for s in g)
        axa.barh(i, n, left=left, color=color, height=0.72, label=lab if i == 0 else None); left += n
axa.set_yticks(range(len(tt))); axa.set_yticklabels([nice(t) for t in tt[::-1]])
axa.set_xlabel("Studies using spatial data"); axa.legend(loc="lower right")
cols = ["Visium", "Visium HD", "Xenium", "CosMx", "MERFISH", "GeoMx", "Stereo-seq", "Slide-seq"]
# tissue and platform of the deposited files where the deposit was re-read (dti, dpl), else as reported in the article
M = np.array([[sum(1 for s in public if t in s.get("dti", [s["ti"]]) and p in s.get("dpl", s["pl"])) for p in cols] for t in tt])
N["public_with_deposit_reread"] = sum("dpl" in s for s in public)
axb = fig.add_axes([0.52, 0.115, 0.445, 0.71])
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#f4f8fd", BLUE, "#0b2e5c"])
axb.imshow(M, cmap=cmap, norm=matplotlib.colors.PowerNorm(0.45), aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        axb.text(j, i, M[i, j], ha="center", va="center", fontsize=6, color="white" if M[i, j] > M.max() * 0.12 else INK)
axb.set_xticks(range(len(cols))); axb.set_xticklabels(cols, rotation=40, ha="left"); axb.xaxis.tick_top()
axb.set_yticks(range(len(tt))); axb.set_yticklabels([nice(t) for t in tt])
axb.tick_params(length=0)
for sp in axb.spines.values(): sp.set_visible(False)
fig.text(0.004, 0.955, "a", fontsize=9, fontweight="bold"); fig.text(0.43, 0.955, "b", fontsize=9, fontweight="bold")
save(fig, "fig3_where")

# Figure 4: checks
fig = plt.figure(figsize=(W, 4.4))
axa = fig.add_axes([0.13, 0.63, 0.34, 0.29]); clean(axa)
cv = N["coverage"]
rows = [("CELLxGENE", cv["cellxgene"]), ("HEST-1k", cv["hest"])]
for i, (name, d) in enumerate(rows[::-1]):
    for off, key, color, lab in ((0.19, "in_corpus", GREY, "Retrieved"), (-0.19, "in_atlas", BLUE, "Read")):
        v = 100 * d[key] / d["studies_with_identifier"]
        axa.barh(i + off, v, height=0.36, color=color, label=lab if i == 0 else None)
        axa.text(v + 1, i + off, f"{d[key]}/{d['studies_with_identifier']}", va="center", fontsize=6.5)
axa.set_yticks([0, 1]); axa.set_yticklabels([r[0] for r in rows[::-1]]); axa.set_xlim(0, 119); axa.set_xticks([0, 50, 100])
axa.set_xlabel("Studies of the external list (%)"); axa.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
axb = fig.add_axes([0.64, 0.63, 0.345, 0.29]); clean(axb)
verd = [("spatial_files", "Spatial file names", BLUE), ("matrix_only", "Matrices only", AQUA), ("other_files", "Opaque names", GREY)]
for i, st in enumerate(("processed", "raw")):
    g, left = N["geo_check"][st], 0; n = sum(g.values())
    for key, lab, color in verd:
        w = 100 * g.get(key, 0) / n
        axb.barh(i, w, left=left, height=0.6, color=color, edgecolor="white", lw=0.6, label=lab if i == 0 else None)
        if w > 9: axb.text(left + w / 2, i, g[key], ha="center", va="center", fontsize=6.5, color="white" if color == BLUE else INK)
        left += w
axb.set_yticks([0, 1]); axb.set_yticklabels([f"Processed only ({sum(N['geo_check']['processed'].values())})",
    f"Raw ({sum(N['geo_check']['raw'].values())})"]); axb.set_xlim(0, 100); axb.set_xlabel("Sampled studies (%)")
axb.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=3, columnspacing=0.8)
def dots(ax, rows, color):
    for i, (label, p, lo, hi) in enumerate(rows[::-1]):
        ax.plot([lo, hi], [i, i], color=color, lw=1.2); ax.plot(p, i, "o", color=color, ms=3.6)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]]); ax.set_xlim(40, 102)
    ax.set_xlabel("Agreement (%)"); ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True); clean(ax)
axc = fig.add_axes([0.13, 0.095, 0.34, 0.37])
tf = N["two_full_readings"]["fields"]
names = [("tissue", "Tissue"), ("species", "Species"), ("condition", "Condition"), ("data_origin", "Data origin"),
         ("deposition", "Deposit status")]
dots(axc, [(lab, *wilson(*tf[f])) for f, lab in names], BLUE)
letter(fig, axa, "a", 0.125); letter(fig, axb, "b", 0.15); letter(fig, axc, "c", 0.125)
if N["review"]:
    axd = fig.add_axes([0.64, 0.095, 0.345, 0.37])
    dots(axd, [(f["label"], *f["agreement_ci"]) for f in N["review"]["fields"]], ORANGE)
    fig.text(0.49, axd.get_position().y1 + 0.008, "d", fontsize=9, fontweight="bold", va="bottom")
save(fig, "fig4_checks")
N["studies_used_by_year"] = N_year_used
json.dump(N, open(OUT / "numbers.json", "w"), indent=1)

# Figure 5 : architecture de mise à jour
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(7.2, 4.2)); ax.set_xlim(0, 4); ax.set_ylim(0, 3); ax.axis("off")
SCRIPT, AGENT, HUMAN = "#dbe7f3", "#f6dcc4", "#dcead6"
def box(x, y, title, sub, color):
    ax.add_patch(FancyBboxPatch((x + .06, y + .12), .84, .66, boxstyle="round,pad=0.02,rounding_size=0.06", fc=color, ec="#555555", lw=.8))
    ax.text(x + .48, y + .57, title, ha="center", va="center", fontsize=8, fontweight="bold")
    ax.text(x + .48, y + .31, sub, ha="center", va="center", fontsize=6.5)
def arrow(a, b):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="->", color="#333333", lw=.9))
box(0, 2, "1. Harvest", "new papers and\npreprint versions", SCRIPT)
box(1, 2, "2. Full text", "download and\nprefilter", SCRIPT)
box(2, 2, "3. Reading", "one record per\npaper", AGENT)
box(3, 2, "4. Merge", "load records,\nkeep study IDs", SCRIPT)
box(3, 1, "5. Repository check", "compare statuses with\nfile lists", SCRIPT)
box(2, 1, "6. Judging", "disagreements decided\nat source", AGENT)
box(1, 1, "7. Build", "data file, pages,\nchecks", SCRIPT)
box(0, 1, "8. Review", "a person approves\nthe update", HUMAN)
box(0, 0, "Publish", "website, API, MCP,\nZenodo version", SCRIPT)
for x in (0, 1, 2): arrow((x + .92, 2.45), (x + 1.04, 2.45))
arrow((3.48, 2.1), (3.48, 1.8))
for x in (3, 2, 1): arrow((x + .04, 1.45), (x - .08, 1.45))
arrow((.48, 1.1), (.48, .8))
for i, (c, t) in enumerate(((SCRIPT, "script"), (AGENT, "language model agent"), (HUMAN, "person"))):
    ax.add_patch(FancyBboxPatch((1.35, .55 - .2 * i), .12, .1, boxstyle="round,pad=0.01", fc=c, ec="#555555", lw=.6))
    ax.text(1.55, .6 - .2 * i, t, va="center", fontsize=7)
fig.tight_layout(pad=.2); save(fig, "fig5_update")
