"""Prépare les lots : études à données propres sans liste de fichiers lisible et non jugées. Texte : disponibilité des données."""
import json, glob, re, sqlite3, time, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path(__file__).resolve().parent; R = D.parent.parent
src = (R / "data/agents14_statut/check.py").read_text()
ns = {"__file__": str(R / "data/agents14_statut/check.py")}
exec(src[:src.index("def check(s):")].replace('out = (D / "candidats.jsonl").open("w"); ', ""), ns)
judged = {x["key"] for f in glob.glob(str(R / "data/agents14_statut/in/*.json")) for x in json.load(open(f))}
S = [s for s in ns["S"] if s["k"] not in judged]
abstracts = dict(sqlite3.connect(f"file:{R}/data/spatial.db?mode=ro", uri=True).execute("select key, abstract from papers"))

def readable(s):
    return any(ns["files"](l[1], l[2]) is not None for l in s["l"] if str(l[3]).startswith("spatial"))

def prepare(s):
    if readable(s): return None
    text = ""
    if s["pmc"]:
        x = ns["get"](f"https://www.ebi.ac.uk/europepmc/webservices/rest/{s['pmc']}/fullTextXML", "epmc", 0.3) or ""
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))
        parts = [m.group(0) for m in re.finditer(r"(?i)(data[ -](and code |and materials |sharing )?(availability|accessibility)|availability of data)[^\n]{0,1500}", plain)]
        parts += [plain[max(0, m.start() - 200):m.end() + 200] for m in list(re.finditer(r"GSE\d{4,}|E-MTAB-\d+|HRA\d{6}|zenodo\.\d{5,}|upon (reasonable )?request|dbGaP|EGA[SD]\d+", plain))[:6]]
        text = " […] ".join(parts)[:4000]
    return {"key": s["k"], "title": s["t"], "status": s["s"], "data_availability": text, "abstract": (abstracts.get(s["k"]) or "")[:1200],
            "links": [l[:4] for l in s["l"]]}

with ThreadPoolExecutor(8) as pool:
    rows = []
    for i, r in enumerate(pool.map(prepare, S), 1):
        if r: rows.append(r)
        if i % 200 == 0: print(i, "/", len(S), len(rows), flush=True)
# sans aucun texte de disponibilité, rien à relire : statut inchangé, compté à part
todo = [r for r in rows if r["data_availability"]]
json.dump([r["key"] for r in rows if not r["data_availability"]], open(D / "sans_texte.json", "w"))
for i in range(0, len(todo), 40):
    json.dump(todo[i:i + 40], open(D / f"in/batch_{i // 40:02d}.json", "w"), ensure_ascii=False, indent=1)
print("fini : sans dépôt lisible", len(rows), "; avec texte à relire", len(todo), "; lots", (len(todo) + 39) // 40)
