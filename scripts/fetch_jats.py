"""Télécharge le texte intégral JATS de preprints bioRxiv/medRxiv, UN à la fois (biorxiv.org répond 429,
puis bloque l'IP, dès quelques requêtes parallèles). Liens pris dans preprint_status (scripts/preprints.py).
Usage : /usr/bin/python3 -I scripts/fetch_jats.py data/spatial.db keys.json
Sortie : data/preprints/jats/<key sans ":">.xml (déjà présents : sautés).
"""
import json, sqlite3, sys, time, urllib.error, urllib.request
from pathlib import Path

db = sqlite3.connect(sys.argv[1])
out = Path(sys.argv[1]).parent / "preprints" / "jats"
out.mkdir(parents=True, exist_ok=True)
ok = fail = 0
for key in json.load(open(sys.argv[2])):
    f = out / (key.replace(":", "_") + ".xml")
    if f.exists(): ok += 1; continue
    row = db.execute("SELECT jats_url FROM preprint_status WHERE key = ?", (key,)).fetchone()
    if not row or not row[0]: print(key, "pas de lien JATS", flush=True); fail += 1; continue
    for attempt in range(6):
        try:
            req = urllib.request.Request(row[0], headers={"User-Agent": "spatial-atlas-scan"})
            with urllib.request.urlopen(req, timeout=60) as r: data = r.read()
            if b"<article" not in data[:5000]: raise ValueError("pas du JATS")
            f.write_bytes(data); ok += 1; break
        except urllib.error.HTTPError as e:
            if e.code == 404: print(key, "404", flush=True); fail += 1; break
            time.sleep(120 if e.code == 429 else 20)
        except Exception as e:
            time.sleep(20)
    else:
        print(key, "échec après 6 essais", flush=True); fail += 1
    time.sleep(4)
print("téléchargés", ok, "échecs", fail)
