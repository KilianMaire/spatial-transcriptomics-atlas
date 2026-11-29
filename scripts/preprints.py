"""Scan des preprints bioRxiv/medRxiv du corpus via api.biorxiv.org.

Pour chaque preprint : dernière version, DOI publié (champ `published`), lien du texte intégral JATS.
Pas de téléchargement JATS ici : biorxiv.org répond 429 dès quelques requêtes parallèles ;
les agents de lecture le récupèrent un par un.
Relancer régulièrement : seuls les preprints encore non publiés sont revérifiés (sauf --all).
Usage : /usr/bin/python3 -I scripts/preprints.py data/spatial.db [--all]
"""
import json, sqlite3, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

DB = sys.argv[1]

def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "spatial-atlas-scan"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            if attempt == 3: raise
            time.sleep(3 * (attempt + 1))

def scan(row):
    key, doi, journal = row
    server = "medrxiv" if journal == "medRxiv" else "biorxiv"
    try:
        c = get(f"https://api.biorxiv.org/details/{server}/{doi}")["collection"]
        if not c: return key, server, doi, None, None, None, "absent de l'API"
        last = c[-1]
        pub = next((v["published"] for v in reversed(c) if v.get("published") not in (None, "", "NA")), None)
        return key, server, doi, int(last["version"]), pub, last["jatsxml"], None
    except Exception as e:
        return key, server, doi, None, None, None, str(e)[:200]

db = sqlite3.connect(DB)
db.execute("""CREATE TABLE IF NOT EXISTS preprint_status (key TEXT PRIMARY KEY, server TEXT, doi TEXT,
    version INTEGER, published_doi TEXT, jats_url TEXT, error TEXT, checked TEXT)""")
rows = db.execute("""SELECT key, doi, journal FROM papers WHERE source = 'PPR' AND journal IN ('bioRxiv', 'medRxiv')
    AND doi IS NOT NULL""" + ("" if "--all" in sys.argv else
    " AND key NOT IN (SELECT key FROM preprint_status WHERE published_doi IS NOT NULL)")).fetchall()
print(len(rows), "preprints à vérifier", flush=True)
today, n = date.today().isoformat(), 0
with ThreadPoolExecutor(2) as pool:
    for key, server, doi, ver, pub, jats, err in pool.map(scan, rows):
        db.execute("INSERT OR REPLACE INTO preprint_status VALUES (?,?,?,?,?,?,?,?)",
                   (key, server, doi, ver, pub, jats, err, today))
        n += 1
        if n % 200 == 0: db.commit(); print(n, flush=True)
db.commit()
for line in db.execute("SELECT count(*), sum(error IS NOT NULL), sum(published_doi IS NOT NULL) FROM preprint_status"):
    print("vérifiés, erreurs, publiés depuis :", line)
