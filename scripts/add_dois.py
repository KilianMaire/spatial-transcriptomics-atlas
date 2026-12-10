"""Ajoute à spatial.db des articles repérés par leur DOI (réseaux sociaux), via Europe PMC, sinon Crossref.

Usage : add_dois.py spatial.db dois.json  -> écrit les clés ajoutées sur la sortie standard (JSON).
"""
import json, re, sqlite3, sys, urllib.parse, urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "spatial-atlas-scan"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

db = sqlite3.connect(sys.argv[1])
known = {d.lower() for (d,) in db.execute("SELECT doi FROM papers WHERE doi IS NOT NULL")}
new = []
for doi in (d.lower() for d in json.load(open(sys.argv[2]))):
    if doi in known: continue
    q = urllib.parse.urlencode({"query": f'DOI:"{doi}"', "resultType": "core", "format": "json"})
    res = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + q)["resultList"]["result"]
    if res:
        r = res[0]; src, ident = r["source"], r["id"]
        types = "; ".join(t for t in (r.get("pubTypeList") or {}).get("pubType", []) if t)
        row = (r.get("pmid"), r.get("pmcid"), r.get("title"), r.get("authorString"),
               (r.get("journalInfo") or {}).get("journal", {}).get("title") or (r.get("bookOrReportDetails") or {}).get("publisher"),
               int(r["pubYear"]) if r.get("pubYear") else None, r.get("firstPublicationDate"), types,
               int(src == "PPR"), int(r.get("isOpenAccess") == "Y"), r.get("citedByCount"), r.get("abstractText"))
    else:
        try: m = get("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
        except Exception as e: print(doi, "introuvable", e, file=sys.stderr); continue
        pre = m.get("type") == "posted-content"
        src, ident = "DOI", doi
        date = (m.get("published") or m.get("posted") or m.get("created"))["date-parts"][0]
        journal = (m.get("container-title") or [None])[0] or ("bioRxiv" if doi.startswith(("10.1101", "10.64898")) else None)
        row = (None, None, (m.get("title") or [None])[0],
               ", ".join(f'{a.get("family", "")} {a.get("given", "")[:1]}'.strip() for a in m.get("author", [])),
               journal, date[0], "-".join(f"{x:02d}" for x in date), "Preprint" if pre else "Journal Article",
               int(pre), 0, None, re.sub(r"<[^>]+>", " ", m.get("abstract", "")) or None)
    key = f"{src}:{ident}"
    pmid, pmcid, title, authors, journal, year, date, types, pre, oa, cited, abstract = row
    db.execute("INSERT OR IGNORE INTO papers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (key, src, ident, pmid, pmcid, doi, title, authors, journal, year, date, types, pre, oa, cited,
                None, None, abstract, 0, int("eview" in types)))
    new.append(key); known.add(doi)
db.commit()
print(f"{len(new)} ajoutés", file=sys.stderr)
json.dump(new, sys.stdout)
