"""Ajout incrémental à spatial.db des papiers indexés par Europe PMC depuis une date (mêmes requêtes que build.py).

Usage : update.py spatial.db AAAA-MM-JJ  -> écrit la liste des nouvelles clés sur la sortie standard (JSON).
"""
import json, sqlite3, sys, time, urllib.parse, urllib.request

API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
BASE = ('"spatial transcriptomics" OR "spatial transcriptomic" OR '
        '"spatially resolved transcriptomics" OR "spatially resolved transcriptomic"')
PLATFORMS = {
    "Xenium": '"xenium"', "Visium": '"visium"', "MERFISH": '"merfish" OR "merscope"',
    "CosMx": '"cosmx"', "GeoMx": '"geomx"', "Stereo-seq": '"stereo-seq"',
    "Slide-seq": '"slide-seq" OR "slide-seqv2"', "seqFISH": '"seqfish" OR "seqfish+"',
    "STARmap": '"starmap"', "DBiT-seq": '"dbit-seq"', "HDST": '"hdst"',
}

def get(params):
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return json.load(r)
        except Exception as e:
            print("retry", attempt, e, file=sys.stderr); time.sleep(5 * (attempt + 1))
    raise RuntimeError(url)

def fetch(query):
    cursor, out = "*", []
    while True:
        d = get({"query": query, "resultType": "core", "pageSize": 1000, "cursorMark": cursor})
        out += d["resultList"]["result"]
        if d.get("nextCursorMark") in (None, cursor) or not d["resultList"]["result"]:
            return out
        cursor = d["nextCursorMark"]

db = sqlite3.connect(sys.argv[1])
since = f' AND FIRST_IDATE:[{sys.argv[2]} TO 3000-01-01]'
known = {k for (k,) in db.execute("SELECT key FROM papers")}
known_doi = {d.lower() for (d,) in db.execute("SELECT doi FROM papers WHERE doi IS NOT NULL")}
new = []

def upsert(r, base):
    key = r["source"] + ":" + r["id"]
    if key not in known and (r.get("doi") or "").lower() in known_doi:
        return None  # même article déjà présent sous une autre clé
    if key not in known and key not in new:
        new.append(key)
    j = (r.get("journalInfo") or {}).get("journal", {})
    mesh = [m["descriptorName"] for m in (r.get("meshHeadingList") or {}).get("meshHeading", [])]
    types = [t for t in (r.get("pubTypeList") or {}).get("pubType", []) if t]
    db.execute("""INSERT INTO papers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(key) DO UPDATE SET matched_base = max(matched_base, excluded.matched_base)""", (
        key, r["source"], r["id"], r.get("pmid"), r.get("pmcid"), r.get("doi"), r.get("title"), r.get("authorString"),
        j.get("title") or r.get("bookOrReportDetails", {}).get("publisher"),
        int(r["pubYear"]) if r.get("pubYear") else None, r.get("firstPublicationDate"), "; ".join(types),
        int(r["source"] == "PPR"), int(r.get("isOpenAccess") == "Y"), r.get("citedByCount"),
        "; ".join(filter(None, (r.get("keywordList") or {}).get("keyword", []))), "; ".join(filter(None, mesh)),
        r.get("abstractText"), base, int(any("eview" in t for t in types))))
    return key

for r in fetch("(" + BASE + ")" + since): upsert(r, 1)
for name, q in PLATFORMS.items():
    for r in fetch("(" + q + ")" + since):
        k = upsert(r, 0)
        if k: db.execute("INSERT OR IGNORE INTO paper_platforms VALUES (?,?)", (k, name))
db.commit()
print(f"{len(new)} nouveaux papiers", file=sys.stderr)
json.dump(new, sys.stdout)
