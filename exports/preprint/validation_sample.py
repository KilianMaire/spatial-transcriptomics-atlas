"""Draw a stratified random sample of records for manual validation (blank columns to fill in by hand).

Usage (from the project root): /usr/bin/python3 -I exports/preprint/validation_sample.py
"""
import csv, json, random
S = json.load(open("site/data/atlas.json"))["studies"]
rng = random.Random(20261228)
sizes = {"raw": 30, "processed": 15, "unclear": 20, "not_deposited": 10, "on_request": 10, "controlled": 10,
         "public_reuse": 15, "not_used": 10}
with open("exports/preprint/validation_sample.csv", "w") as fh:
    w = csv.writer(fh)
    w.writerow(["atlas_id", "url", "title", "confidence", "platforms", "species", "tissue", "condition", "status",
                "data_links", "ok_platforms", "ok_species", "ok_tissue", "ok_condition", "ok_status",
                "correct_status_if_wrong", "comment"])
    for status, n in sizes.items():
        for s in rng.sample(sorted((s for s in S if s["s"] == status), key=lambda s: s["id"]), n):
            url = f"https://doi.org/{s['doi']}" if s["doi"] else f"https://europepmc.org/article/{s['k'].replace(':', '/')}"
            w.writerow([s["id"], url, s["t"], s["cf"], "; ".join(s["pl"]), "; ".join(s["sp"]), s["ti"], s["c"], s["s"],
                        " ".join(l[2] or l[1] or "" for l in s["l"] if l[3].startswith("spatial"))] + [""] * 7)
