"""Selection-corrected and confounder-adjusted estimates for journal articles with their own data. Writes estimate.json.

Usage (from the project root): /usr/bin/python3 -I exports/preprint/estimate.py
Design-weighted estimate: articles with a detected accession were all read; those without were read in part, and a
simple random sample of the unread remainder (random_sample/) stands for that remainder.
"""
import collections as C, glob, json, random, sqlite3
from pathlib import Path
OUT = Path("exports/preprint")
db = sqlite3.connect("file:data/spatial.db?mode=ro", uri=True)
S = json.load(open("site/data/atlas.json"))["studies"]
signal = {k for k, v in db.execute("select key, has_open_data from paper_data") if v}
added = set()
for f in glob.glob("data/agents12/out/*.jsonl"):
    added |= {json.loads(l)["key"] for l in open(f) if l.strip()}
art = [s for s in S if s["s"] not in ("not_used", "public_reuse") and not s["pre"]]
pub = lambda s: s["s"] in ("raw", "processed")
GROUPS = {"all": lambda s: True, "2021-2023": lambda s: s["y"] in (2021, 2022, 2023), "2024-2026": lambda s: s["y"] in (2024, 2025, 2026), "human": lambda s: s["sp"] == ["human"], "mouse": lambda s: s["sp"] == ["mouse"]}
res = {"added_studies": len([s for s in S if s["k"] in added]), "added_articles": len([s for s in art if s["k"] in added])}

# proportions without the studies taken from a catalogue of public data
core = [s for s in art if s["k"] not in added]
res["without_added"] = {g: [sum(map(pub, x)), len(x)] for g, f in GROUPS.items() for x in [[s for s in core if f(s)]]}
res["verified_only"] = [sum(pub(s) and any(l[3].startswith("spatial") and l[4] for l in s["l"]) for s in core), len(core)]

# Mantel-Haenszel mouse minus human difference within strata
def mh(strata_key):
    cells = C.defaultdict(lambda: {"human": [], "mouse": []})
    for s in core:
        for g in ("human", "mouse"):
            if GROUPS[g](s): cells[strata_key(s)][g].append(pub(s))
    parts = [(c["human"], c["mouse"]) for c in cells.values() if c["human"] and c["mouse"]]
    w = [len(h) * len(m) / (len(h) + len(m)) for h, m in parts]
    d = [sum(m) / len(m) - sum(h) / len(h) for h, m in parts]
    est = sum(a * b for a, b in zip(w, d)) / sum(w)
    var = sum(a * a * (sum(h) / len(h) * (1 - sum(h) / len(h)) / len(h) + sum(m) / len(m) * (1 - sum(m) / len(m)) / len(m))
              for a, (h, m) in zip(w, parts)) / sum(w) ** 2
    return [round(100 * est, 1), round(100 * (est - 1.96 * var ** .5), 1), round(100 * (est + 1.96 * var ** .5), 1)]
res["mouse_minus_human"] = {"unadjusted": mh(lambda s: 0), "platform": mh(lambda s: s["mp"]), "tissue": mh(lambda s: s["ti"]),
    "condition": mh(lambda s: s["c"]), "year": mh(lambda s: s["y"]), "platform and tissue": mh(lambda s: (s["mp"], s["ti"]))}

# design-weighted estimate
sample = [json.loads(l) for f in sorted(glob.glob(str(OUT / "random_sample/out/batch_*.jsonl"))) for l in open(f) if l.strip()]
design = json.load(open(OUT / "random_sample/design.json"))
if len(sample) == design["sample"]:
    years = dict(db.execute("select key, year from papers"))
    # statuses re-judged at source, applied as scripts/export_site.py does for the atlas
    verdicts = {d["key"]: d["status"] for l in open(OUT / "random_sample/rejudged.jsonl") if l.strip()
                for d in [json.loads(l)] if d["confidence"] != "low"}
    def rec(r):  # sample record -> same attributes as an atlas study
        own = bool(r.get("spatial_used_for_real")) and r.get("spatial_data_origin") in ("own", "both")
        status = verdicts.get(r["key"], {"yes": "raw", "processed_only": "processed"}.get(r.get("own_spatial_data_deposited")))
        return {"own": own, "public": own and status in ("raw", "processed"),
                "y": years[r["key"]],
                "sp": sorted(r.get("species") or [])}
    smp = [rec(r) for r in sample]
    W = design["frame"] / design["sample"]
    rng = random.Random(3)
    def weighted(f, draw):
        read = [s for s in art if f(s)]
        g = [r for r in draw if r["own"] and f(r)]
        return (sum(map(pub, read)) + W * sum(r["public"] for r in g)) / (len(read) + W * len(g))
    res["sample"] = {"n": len(smp), "own": sum(r["own"] for r in smp), "public": sum(r["public"] for r in smp),
                     "frame": design["frame"], "abstract_only_low": sum(r.get("confidence") == "low" for r in sample)}
    res["weighted"] = {}
    for name, f in GROUPS.items():
        boot = sorted(weighted(f, [rng.choice(smp) for _ in smp]) for _ in range(5000))
        g = [r for r in smp if r["own"] and f(r)]
        res["weighted"][name] = {"pct_ci": [round(100 * x, 1) for x in (weighted(f, smp), boot[124], boot[4874])],
                                 "sample_public": sum(r["public"] for r in g), "sample_own": len(g)}
json.dump(res, open(OUT / "estimate.json", "w"), indent=1)
print(json.dumps(res, indent=1))
