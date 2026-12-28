"""Coverage of the atlas against two external lists (CELLxGENE spatial collections, HEST-1k).

Inputs (downloaded 2026-12-28):
  https://api.cellxgene.cziscience.com/curation/v1/collections   -> cxg.json
  https://raw.githubusercontent.com/mahmoodlab/HEST/main/assets/HEST_v1_1_0.csv -> hest.csv
Usage: python3 -I coverage.py spatial.db cxg.json hest.csv out.json
"""
import csv, functools, json, re, sqlite3, subprocess, sys, time, urllib.parse

db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)

def index(sql):
    out = {"doi": set(), "pmid": set(), "pmc": set()}
    for doi, pmid, pmc in db.execute(sql):
        if doi: out["doi"].add(doi.lower())
        if pmid: out["pmid"].add(pmid)
        if pmc: out["pmc"].add(pmc.upper())
    return out

corpus = index("SELECT doi, pmid, pmcid FROM papers")
atlas = index("""SELECT p.doi, p.pmid, p.pmcid FROM atlas_papers a JOIN papers p USING (key)
                 UNION SELECT s.published_doi, NULL, NULL FROM preprint_status s JOIN atlas_papers a USING (key)""")
has = lambda ix, ids: any(v in ix[k] for k, v in ids)

@functools.cache
def crossref_pii(pii):
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode({"filter": "alternative-id:" + pii, "rows": 1})
    p = subprocess.run(["curl", "-s", "-m", "40", "--retry", "2", url], capture_output=True, text=True)
    items = json.loads(p.stdout)["message"]["items"] if p.stdout.startswith("{") else []
    time.sleep(1)
    return items[0]["DOI"] if items else None

def ident(link):
    u = urllib.parse.unquote(link)
    if m := re.search(r"(PMC\d+)", u): return ("pmc", m[1])
    if m := re.search(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)", u): return ("pmid", m[1])
    if m := re.search(r"(10\.\d{4,9}/[^?#\s]+)", u): return ("doi", re.sub(r"(v\d+)?(\.full)?$", "", m[1]).lower())
    if m := re.search(r"nature\.com/articles/([a-z0-9-]+)", u): return ("doi", "10.1038/" + m[1])
    if m := re.search(r"(S\d{4}-?\d{4}\(?\d\d\)?\d{5}-?[\dX])", u):
        doi = crossref_pii(re.sub(r"[()-]", "", m[1])) or crossref_pii(m[1])
        if doi: return ("doi", doi.lower())
    return None

def measure(studies):  # {study label: set of identifiers}
    n = len(studies)
    c = sum(has(corpus, v) for v in studies.values())
    a = sum(has(atlas, v) for v in studies.values())
    return {"studies_with_identifier": n, "in_corpus": c, "in_atlas": a}

res = {}
SPATIAL = {"Visium Spatial Gene Expression V1", "Slide-seqV2", "MERFISH"}
cxg, nodoi = {}, 0
for col in json.load(open(sys.argv[2])):
    if not any(a["label"] in SPATIAL for d in col["datasets"] for a in d.get("assay", [])): continue
    ids = set()
    if col.get("doi"): ids.add(("doi", col["doi"].lower()))
    if ids: cxg[col["collection_id"]] = ids
    else: nodoi += 1
res["cellxgene"] = {**measure(cxg), "collections_without_doi": nodoi}

hest, unresolved, nolink = {}, set(), 0
for r in csv.DictReader(open(sys.argv[3], encoding="utf-8-sig")):
    link = r["study_link"].strip()
    if not link.startswith("http"): nolink += 1; continue
    i = ident(link)
    if i: hest[i] = {i}
    else: unresolved.add(link)
res["hest"] = {**measure(hest), "samples_without_link": nolink, "unresolved_links": sorted(unresolved)}
json.dump(res, open(sys.argv[4], "w"), indent=1)
print(json.dumps(res, indent=1))
