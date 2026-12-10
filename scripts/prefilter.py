"""Télécharge le texte intégral des nouveaux papiers (hors revues, éditoriaux, résumés de congrès) et garde
ceux qui nomment une plateforme spatiale ou citent un dépôt de données.

Usage : prefilter.py spatial.db dossier_textes keys.json [keys.json ...]  -> écrit la sélection (JSON).
Les preprints bioRxiv/medRxiv sont lus dans data/preprints/jats/ (scripts/fetch_jats.py).
"""
import json, re, sqlite3, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PLAT = re.compile(r"xenium|visium|merfish|merscope|cosmx|geomx|stereo-?seq|slide-?seq|seqfish|starmap|dbit-?seq|\bhdst\b", re.I)
DATA = re.compile(r"\b(GSE\d{4,}|PRJ[EDN][A-Z]\d+|[SE]RP\d{5,}|E-MTAB-\d+|HRA\d{5,}|OMIX\d{5,}|CNP\d{6,}|S-BSST\d+|EGA[SD]\d+)\b"
                  r"|10\.5281/zenodo|10\.6084/m9|10\.5061/dryad|10\.17632/|cellxgene|10xgenomics\.com", re.I)
db = sqlite3.connect(sys.argv[1]); db.row_factory = sqlite3.Row
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
keys = [k for f in sys.argv[3:] for k in json.load(open(f))]
rows = [db.execute("""SELECT *, (SELECT group_concat(platform) FROM paper_platforms pp WHERE pp.key = p.key) AS platforms
                      FROM papers p WHERE key = ?""", (k,)).fetchone() for k in keys]
rows = [r for r in rows if not r["is_review"] and not re.search("editorial|abstract|erratum|comment|correction|news",
                                                                r["pub_types"] or "", re.I)]

def text(r):
    if r["is_preprint"]:
        f = Path(sys.argv[1]).parent / "preprints" / "jats" / (r["key"].replace(":", "_") + ".xml")
    else:
        f = out / (r["key"].replace(":", "_") + ".xml")
        if not f.exists() and r["pmcid"]:
            for url in (f"https://www.ebi.ac.uk/europepmc/webservices/rest/{r['pmcid']}/fullTextXML",
                        f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={r['pmcid'][3:]}"):
                try:
                    with urllib.request.urlopen(url, timeout=60) as h: data = h.read()
                    if b"<body" in data: f.write_bytes(data); break
                except Exception:
                    pass
    return (f, f.read_text(errors="ignore")) if f.exists() else (None, "")

sel = []
with ThreadPoolExecutor(3) as ex:
    for r, (f, t) in zip(rows, ex.map(text, rows)):
        blob = t + " " + (r["title"] or "") + " " + (r["abstract"] or "")
        if r["platforms"] or PLAT.search(t) or DATA.search(blob):
            sel.append({**{c: r[c] for c in ("key", "pmid", "pmcid", "doi", "title", "journal", "year", "is_preprint",
                                             "open_access", "platforms", "abstract")},
                        "jats_file": str(f.resolve()) if f else None})
print(f"{len(rows)} candidats, {len(sel)} retenus, {sum(1 for s in sel if s['jats_file'])} avec texte", file=sys.stderr)
json.dump(sel, sys.stdout, ensure_ascii=False)
