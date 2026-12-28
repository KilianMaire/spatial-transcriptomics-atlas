"""Stratified sample of 120 studies for an independent, blinded re-extraction by a language model.

Usage (from the project root): /usr/bin/python3 -I exports/preprint/review/sample.py <blind_dir>
Writes exports/preprint/review/sheet.csv (atlas values plus empty columns for a later human check), key.json
(sample number -> atlas study, never given to the readers) and <blind_dir>/in/batch_*.json (bibliography only).
"""
import csv, json, random, sqlite3, sys
from pathlib import Path
OUT, BLIND = Path("exports/preprint/review"), Path(sys.argv[1])
atlas = json.load(open("site/data/atlas.json"))
db = sqlite3.connect("file:data/spatial.db?mode=ro", uri=True)
SIZES = {"raw": 30, "processed": 15, "unclear": 20, "not_deposited": 10, "on_request": 10, "controlled": 10,
         "public_reuse": 15, "not_used": 10}
rng = random.Random(20261229)
chosen = []
for status, n in SIZES.items():
    pool = sorted((s for s in atlas["studies"] if s["s"] == status), key=lambda s: s["id"])
    chosen += rng.sample(pool, n)
rng.shuffle(chosen)
key, blind = {}, []
with open(OUT / "sheet.csv", "w") as fh:
    w = csv.writer(fh)
    w.writerow(["n", "atlas_id", "url", "title", "platforms", "species", "tissue", "condition", "status", "data_links",
                "human_ok_platforms", "human_ok_species", "human_ok_tissue", "human_ok_condition", "human_ok_status",
                "human_comment"])
    for i, s in enumerate(chosen, 1):
        n = f"R{i:03d}"
        url = f"https://doi.org/{s['doi']}" if s["doi"] else f"https://europepmc.org/article/{s['k'].replace(':', '/')}"
        w.writerow([n, s["id"], url, s["t"], "; ".join(s["pl"]), "; ".join(s["sp"]), s["ti"], s["c"], s["s"],
                    " ".join(l[2] or l[1] or "" for l in s["l"] if l[3].startswith("spatial"))] + [""] * 6)
        key[n] = {"atlas_id": s["id"], "key": s["k"], "stratum": s["s"]}
        abstract, = db.execute("select abstract from papers where key = ?", (s["k"],)).fetchone() or (None,)
        blind.append({"n": n, "title": s["t"], "doi": s["doi"], "pmid": s["pmid"], "pmcid": s["pmc"],
                      "journal": s["j"], "year": s["y"], "abstract": abstract})
json.dump({"release": atlas["generated"], "seed": 20261229, "sizes": SIZES, "records": key},
          open(OUT / "key.json", "w"), indent=1)
for b in range(0, len(blind), 20):
    json.dump(blind[b:b + 20], open(BLIND / "in" / f"batch_{b // 20}.json", "w"), ensure_ascii=False, indent=1)
