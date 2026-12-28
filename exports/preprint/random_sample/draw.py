"""Simple random sample of journal articles that name a platform, had no detected data accession and were never read.

Usage (from the project root): /usr/bin/python3 -I exports/preprint/random_sample/draw.py
These records are read only to correct the selection bias of the estimate; they are not loaded into the atlas.
"""
import json, random, re, sqlite3
from pathlib import Path
db = sqlite3.connect("file:data/spatial.db?mode=ro", uri=True); db.row_factory = sqlite3.Row
OUT = Path("exports/preprint/random_sample")
signal = {k for k, v in db.execute("select key, has_open_data from paper_data") if v}
read = {k for k, in db.execute("select key from atlas_papers")}
named = {k for k, in db.execute("select distinct key from paper_platforms")}
exc = re.compile("editorial|abstract|erratum|comment|correction|news", re.I)
frame = sorted(r["key"] for r in db.execute("select key, is_review, is_preprint, pub_types from papers")
               if not r["is_review"] and not r["is_preprint"] and not exc.search(r["pub_types"] or "")
               and r["key"] in named and r["key"] not in signal and r["key"] not in read)
sample = random.Random(20261230).sample(frame, 300)
rows = []
for k in sample:
    r = db.execute("""select key, pmid, pmcid, doi, title, journal, year, is_preprint, open_access, abstract,
                      (select group_concat(platform) from paper_platforms pp where pp.key = p.key) as platforms
                      from papers p where key = ?""", (k,)).fetchone()
    rows.append(dict(r))
for i in range(4):
    json.dump(rows[i * 75:(i + 1) * 75], open(OUT / "in" / f"batch_{i}.json", "w"), ensure_ascii=False, indent=1)
json.dump({"frame": len(frame), "sample": len(sample), "seed": 20261230}, open(OUT / "design.json", "w"))
print(len(frame), "in frame;", sum(1 for r in rows if r["pmcid"]), "of 300 with PMC full text")
