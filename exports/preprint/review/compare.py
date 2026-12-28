"""Compare the atlas with the blinded re-extraction, prepare adjudication, then compute the final rates.

  /usr/bin/python3 -I exports/preprint/review/compare.py prepare <adj_dir>   # writes disagreements (A/B blinded)
  /usr/bin/python3 -I exports/preprint/review/compare.py score               # reads review/adjudication/*.jsonl
"""
import collections as C, glob, json, random, sys
from pathlib import Path
OUT = Path("exports/preprint/review")
key = json.load(open(OUT / "key.json"))["records"]
atlas = {s["id"]: s for s in json.load(open("site/data/atlas.json"))["studies"]}
blind = {}
for f in sorted(glob.glob(str(OUT / "blind" / "batch_*.jsonl"))):
    for line in open(f):
        if line.strip(): r = json.loads(line); blind[r["n"]] = r
assert set(blind) == set(key), "missing records"
FIELDS = [("used", "Spatial data used"), ("platforms", "Set of platforms"), ("main", "Main platform"),
          ("species", "Species"), ("tissue", "Tissue"), ("condition", "Condition"), ("status", "Deposit status")]

def status(used, origin, dep):
    if not used: return "not_used"
    if origin == "public_reuse": return "public_reuse"
    return {"yes": "raw", "processed_only": "processed", "controlled": "controlled", "on_request": "on_request",
            "no": "not_deposited"}.get(dep, "unclear")
def plats(v): return sorted({p.lower() if p.startswith("autre:") else p for p in v or [] if p != "autre:unspecified"})
def species(v): return sorted({str(x).lower().replace("other:", "") for x in v or []})
def of_atlas(s):
    return {"used": s["s"] != "not_used", "platforms": plats(s["pl"]), "main": s["mp"], "species": species(s["sp"]),
            "tissue": s["ti"], "condition": s["c"], "status": s["s"]}
def of_blind(r):
    return {"used": bool(r["spatial_used"]), "platforms": plats(r["platforms"]), "main": r["main_platform"],
            "species": species(r["species"]), "tissue": r["tissue"], "condition": r["condition"],
            "status": status(r["spatial_used"], r["data_origin"], r["deposition"])}
pairs = {n: (of_atlas(atlas[k["atlas_id"]]), of_blind(blind[n])) for n, k in key.items()}
diffs = [(n, f) for n in sorted(pairs) for f, _ in FIELDS if pairs[n][0][f] != pairs[n][1][f]]
rng = random.Random(7)
order = {(n, f): rng.random() < 0.5 for n, f in diffs}     # True: atlas is value A

if sys.argv[1] == "prepare":
    bib = {}
    for f in glob.glob(sys.argv[2] + "/../in/batch_*.json"):
        for r in json.load(open(f)): bib[r["n"]] = r
    items = C.defaultdict(list)
    for n, f in diffs:
        a, b = pairs[n][0][f], pairs[n][1][f]
        if not order[(n, f)]: a, b = b, a
        items[n].append({"field": f, "A": a, "B": b})
    rows = [{**bib[n], "disagreements": items[n]} for n in sorted(items)]
    size = (len(rows) + 3) // 4
    for i in range(4):
        json.dump(rows[i * size:(i + 1) * size], open(f"{sys.argv[2]}/adj_{i}.json", "w"), ensure_ascii=False, indent=1)
    print(len(rows), "studies with disagreements,", len(diffs), "fields", C.Counter(f for _, f in diffs))
else:
    verdict = {}
    for f in glob.glob(str(OUT / "adjudication" / "*.jsonl")):
        for line in open(f):
            if line.strip(): r = json.loads(line); verdict[(r["n"], r["field"])] = r["verdict"]
    missing = [d for d in diffs if d not in verdict]
    assert not missing, missing[:5]
    def atlas_wrong(n, f):
        if pairs[n][0][f] == pairs[n][1][f]: return False
        v = verdict[(n, f)]
        return v == "neither" or v == ("B" if order[(n, f)] else "A")
    pop = C.Counter(s["s"] for s in atlas.values())
    strata = C.defaultdict(list)
    for n, k in key.items(): strata[k["stratum"]].append(n)
    weight = {st: pop[st] / len(atlas) for st in strata}
    boot = random.Random(11)
    draws = [{st: [boot.choice(v) for _ in v] for st, v in strata.items()} for _ in range(10000)]
    def estimate(hit):
        est = lambda sample: 100 * sum(weight[st] * sum(hit(n) for n in v) / len(v) for st, v in sample.items())
        vals = sorted(est(d) for d in draws)
        return [round(est(strata), 1), round(vals[249], 1), round(vals[9749], 1)]
    res = {"n": len(key), "abstract_only": sum(r["text_access"] == "abstract_only" for r in blind.values()),
           "disagreements": len(diffs), "verdicts": dict(C.Counter(
               "atlas" if v == ("A" if order[d] else "B") else "re-extraction" if v in "AB" else v
               for d, v in verdict.items() if d in order)), "fields": []}
    for f, label in FIELDS:
        res["fields"].append({"field": f, "label": label,
            "raw_agree": sum(pairs[n][0][f] == pairs[n][1][f] for n in key),
            "agreement_ci": estimate(lambda n: pairs[n][0][f] == pairs[n][1][f]),
            "atlas_errors": sum(atlas_wrong(n, f) for n in key),
            "error_ci": estimate(lambda n: atlas_wrong(n, f))})
    full = [n for n in key if blind[n]["text_access"] == "full_text"]
    res["full_text_only"] = {"n": len(full), "errors": {f: sum(atlas_wrong(n, f) for n in full) for f, _ in FIELDS}}
    res["errors_by_record"] = sum(any(atlas_wrong(n, f) for f, _ in FIELDS) for n in key)
    json.dump(res, open(OUT / "results.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
