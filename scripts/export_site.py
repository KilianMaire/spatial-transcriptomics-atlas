"""Exporte l'atlas (une ligne par étude) en JSON compact pour le site statique."""
import json, sqlite3, sys
db = sqlite3.connect(sys.argv[1]); db.row_factory = sqlite3.Row
def status(r):
    if not r["spatial_used_for_real"]: return "not_used"
    if r["spatial_data_origin"] == "public_reuse": return "public_reuse"
    return {"yes": "raw", "processed_only": "processed", "controlled": "controlled", "on_request": "on_request",
            "no": "not_deposited"}.get(r["own_spatial_data_deposited"], "unclear")
rows = db.execute("""select a.*, (select count(*) from atlas_papers b where b.study_id = a.study_id) as n_versions
                     from atlas a where a.key = a.study_id""").fetchall()
links = {}
for l in db.execute("select key, repo, accession, url, content, verified from atlas_data_links where content like 'spatial%' or content = 'scrna'"):
    links.setdefault(l["key"], []).append([l["repo"], l["accession"], l["url"], l["content"], l["verified"]])
# liens des autres versions de l'étude
for k, sid in db.execute("select key, study_id from atlas_papers where key != study_id"):
    links.setdefault(sid, []).extend(links.get(k, []))
# Identifiant atlas stable (STA-00001…) : attribué une fois, gardé pour toutes les versions de l'étude
db.execute("CREATE TABLE IF NOT EXISTS atlas_ids (key TEXT PRIMARY KEY, sta TEXT NOT NULL)")
known = dict(db.execute("SELECT key, sta FROM atlas_ids"))
members = {}
for k, sid in db.execute("SELECT key, study_id FROM atlas_papers"): members.setdefault(sid, []).append(k)
# identifiants retirés par une fusion : gardés pour rediriger les anciennes citations, jamais réattribués
db.execute("CREATE TABLE IF NOT EXISTS atlas_aliases (old TEXT PRIMARY KEY, new TEXT NOT NULL)")
retired = [o for o, in db.execute("SELECT old FROM atlas_aliases")]
nxt = max([int(v[4:]) for v in [*known.values(), *retired]] or [0]) + 1
sta, used = {}, set()
for r in sorted(rows, key=lambda r: r["key"]):
    # étude séparée d'un ancien regroupement : l'identifiant reste à la première étude (ordre des clés), les autres en reçoivent un neuf
    old = sorted(known[k] for k in members.get(r["key"], [r["key"]]) if k in known and known[k] not in used)
    if old: sta[r["key"]] = old[0]
    else: sta[r["key"]] = f"STA-{nxt:05d}"; nxt += 1
    used.add(sta[r["key"]])
    for k in members.get(r["key"], [r["key"]]):
        db.execute("INSERT OR REPLACE INTO atlas_ids VALUES (?, ?)", (k, sta[r["key"]]))
current = dict(db.execute("SELECT key, sta FROM atlas_ids"))
for k, v in known.items():
    if v not in used and current[k] in used:
        db.execute("UPDATE atlas_aliases SET new = ? WHERE new = ?", (current[k], v))
        db.execute("INSERT OR REPLACE INTO atlas_aliases VALUES (?, ?)", (v, current[k]))
aliases = {o: n for o, n in db.execute("SELECT old, new FROM atlas_aliases ORDER BY old") if o not in used and n in used}
db.commit()
# plateforme, tissu et espèce des données réellement déposées (relecture des dépôts, data/agents13_depot)
from pathlib import Path
deposit = {}
for f in sorted(Path(__file__).resolve().parent.parent.glob("data/agents13_depot/out/batch_*.jsonl")):
    for line in open(f):
        if line.strip():
            d = json.loads(line); deposit[d["key"]] = d
# statut de dépôt rejugé à la source (data/agents14_statut), appliqué avant plateforme et tissu
verdicts = {}
for f in sorted(Path(__file__).resolve().parent.parent.glob("data/agents14_statut/out/batch_*.jsonl")):
    for line in open(f):
        if line.strip():
            d = json.loads(line); verdicts[d["key"]] = d
# passe Haiku : seuls les avis de Sonnet (contrôle et jugement des changements proposés) sont appliqués
for name in ("aveugle_out", "reste_a_out", "reste_b_out"):
    f = Path(__file__).resolve().parent.parent / f"data/agents15_haiku/{name}.jsonl"
    if f.exists():
        for line in open(f):
            if line.strip():
                d = json.loads(line); verdicts.setdefault(d["key"], d)
out = []
for r in rows:
    seen, ls = set(), []
    for l in links.get(r["key"], []):
        ident = (l[1] or l[2] or "").upper()
        if ident and ident not in seen: seen.add(ident); ls.append(l)
    out.append({
        "id": sta[r["key"]], "k": r["key"], "t": r["title"], "doi": r["doi"], "pmid": r["pmid"], "pmc": r["pmcid"], "j": r["journal"],
        "y": r["year"], "pre": r["is_preprint"], "pl": [p for p in (r["platforms_used"] or "").split("; ") if p],
        "mp": r["main_platform"], "res": r["resolution"], "pan": r["panel"], "ns": r["n_sections"],
        "ti": r["tissue"], "tia": [t for t in (r["tissues_all"] or "").split(", ") if t], "td": r["tissue_detail"],
        "sp": [s for s in (r["species"] or "").split(", ") if s], "c": r["condition"], "dd": r["disease_detail"],
        "st": r["sample_type"], "prep": r["sample_prep"], "op": r["other_platforms"], "ru": r["reused_datasets"],
        "s": status(r), "cf": r["confidence"], "no": r["notes"], "l": ls,
    })
    d, o, v = deposit.get(r["key"]), out[-1], verdicts.get(r["key"])
    if v and v.get("confidence") != "low" and o["s"] not in ("not_used",):
        new = [[x.get("repo"), x.get("accession"), x.get("url"), x.get("content"), 1] for x in v.get("links") or [] if str(x.get("content")).startswith("spatial")]
        # jamais « téléchargeable » sans lien à suivre
        if v["status"] not in ("raw", "processed") or new or any(str(x[3]).startswith("spatial") for x in o["l"]):
            o["s"] = v["status"]
        if new:  # les liens spatiaux vérifiés remplacent les anciens ; les autres (scRNA) restent
            ids = {(x[1] or x[2] or "").upper() for x in new}
            o["l"] = new + [x for x in o["l"] if not str(x[3]).startswith("spatial") and (x[1] or x[2] or "").upper() not in ids]
    if d and d.get("confidence") != "low" and o["s"] in ("raw", "processed"):
        if not d["own_deposit"]:
            if d.get("confidence") == "high": o["s"] = "public_reuse"
        elif d["deposited_platforms"] and d["deposited_tissues"]:
            o["dpl"] = [x for x in d["deposited_platforms"] if not x.startswith("autre:")] or d["deposited_platforms"]
            o["dti"], o["dsp"] = [{"muscle": "skeletal_muscle"}.get(t, t) for t in d["deposited_tissues"]], d["deposited_species"] or o["sp"]
CITATION = "Maire, K. (2026). Spatial Transcriptomics Data Atlas [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24391974"
json.dump({"generated": sys.argv[3], "license": "CC BY 4.0", "citation": CITATION, "aliases": aliases, "studies": out}, open(sys.argv[2], "w"), ensure_ascii=False, separators=(",", ":"))
from collections import Counter
print(len(out), "études", Counter(o["s"] for o in out))
