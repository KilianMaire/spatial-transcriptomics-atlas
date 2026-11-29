"""Construit spatial.db à partir d'Europe PMC (texte intégral)."""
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

def fetch(query, result_type):
    cursor, out = "*", []
    while True:
        d = get({"query": query, "resultType": result_type, "pageSize": 1000, "cursorMark": cursor})
        out += d["resultList"]["result"]
        print(f"  {len(out)}/{d['hitCount']}", file=sys.stderr)
        if d.get("nextCursorMark") in (None, cursor) or not d["resultList"]["result"]:
            return out
        cursor = d["nextCursorMark"]

db = sqlite3.connect(sys.argv[1])
db.executescript("""
DROP TABLE IF EXISTS papers; DROP TABLE IF EXISTS paper_platforms;
CREATE TABLE papers (key TEXT PRIMARY KEY, source TEXT, id TEXT, pmid TEXT, pmcid TEXT,
  doi TEXT, title TEXT, authors TEXT, journal TEXT, year INTEGER, pub_date TEXT,
  pub_types TEXT, is_preprint INTEGER, open_access INTEGER, cited_by INTEGER,
  keywords TEXT, mesh TEXT, abstract TEXT, matched_base INTEGER);
CREATE TABLE paper_platforms (key TEXT, platform TEXT, PRIMARY KEY (key, platform));
""")

def upsert(r, base):
    j = (r.get("journalInfo") or {}).get("journal", {})
    mesh = [m["descriptorName"] for m in (r.get("meshHeadingList") or {}).get("meshHeading", [])]
    db.execute("""INSERT INTO papers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(key) DO UPDATE SET matched_base = max(matched_base, excluded.matched_base)""", (
        r["source"] + ":" + r["id"], r["source"], r["id"], r.get("pmid"), r.get("pmcid"),
        r.get("doi"), r.get("title"), r.get("authorString"),
        j.get("title") or r.get("bookOrReportDetails", {}).get("publisher"),
        int(r["pubYear"]) if r.get("pubYear") else None, r.get("firstPublicationDate"),
        "; ".join(filter(None, (r.get("pubTypeList") or {}).get("pubType", []))), int(r["source"] == "PPR"),
        int(r.get("isOpenAccess") == "Y"), r.get("citedByCount"),
        "; ".join(filter(None, (r.get("keywordList") or {}).get("keyword", []))), "; ".join(filter(None, mesh)),
        r.get("abstractText"), base))

print("BASE", file=sys.stderr)
for r in fetch(BASE, "core"): upsert(r, 1)
db.commit()
for name, q in PLATFORMS.items():
    print(name, file=sys.stderr)
    for r in fetch(q, "core"):
        upsert(r, 0)
        db.execute("INSERT OR IGNORE INTO paper_platforms VALUES (?,?)", (r["source"] + ":" + r["id"], name))
    db.commit()
db.commit()
