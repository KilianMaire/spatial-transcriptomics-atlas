"""Ajoute à spatial.db la disponibilité des données (accessions, data availability, GEO)."""
import json, sqlite3, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, sys.path[0])
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
ANNOT = "https://www.ebi.ac.uk/europepmc/annotations_api/annotationsByArticleIds"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"

UNION = ('"spatial transcriptomics" OR "spatial transcriptomic" OR "spatially resolved transcriptomics" OR '
         '"spatially resolved transcriptomic" OR "xenium" OR "visium" OR "merfish" OR "merscope" OR "cosmx" OR '
         '"geomx" OR "stereo-seq" OR "slide-seq" OR "slide-seqv2" OR "seqfish" OR "seqfish+" OR "starmap" OR '
         '"dbit-seq" OR "hdst"')
DA_TERMS = {  # terme -> (dépôt, statut)
    '"zenodo"': ("Zenodo", "open"), '"figshare"': ("figshare", "open"), '"dryad"': ("Dryad", "open"),
    '"mendeley data"': ("Mendeley Data", "open"), '"10xgenomics.com" OR "10x genomics website"': ("10x Genomics", "open"),
    '"cellxgene"': ("CELLxGENE", "open"), '"htan"': ("HTAN", "open"), '"synapse.org" OR "synapse id"': ("Synapse", "open"),
    '"gene expression omnibus" OR "GEO"': ("GEO", "open"), '"arrayexpress" OR "biostudies"': ("ArrayExpress/BioStudies", "open"),
    '"sequence read archive" OR "SRA"': ("SRA", "open"), '"cngb" OR "cngbdb" OR "stomicsdb" OR "STOmics DB"': ("CNGB/STOmicsDB", "open"),
    '"EGA" OR "european genome-phenome archive"': ("EGA", "controlled"), '"dbgap"': ("dbGaP", "controlled"),
    '"GSA-Human" OR "genome sequence archive for human"': ("GSA-Human", "controlled"),
    '"upon request" OR "on request" OR "reasonable request"': ("on request", "on_request"),
}
OPEN_URI = {"geo": "GEO", "arrayexpress": "ArrayExpress/BioStudies", "biostudies": "ArrayExpress/BioStudies",
            "bioproject": "BioProject", "ena.embl": "ENA/SRA", "insdc.sra": "ENA/SRA", "sra": "ENA/SRA",
            "biosample": "BioSample"}
ENA_OK = __import__("re").compile(r"^(PRJ[EDN][A-Z]\d+|[EDS]R[APRSX]\d{5,})$")
DATA_DOI = {"10.5281/zenodo": "Zenodo", "10.6084/m9.figshare": "figshare", "10.5061/dryad": "Dryad", "10.17632/": "Mendeley Data"}
CONTROLLED_URI = {"ega.study": "EGA", "ega.dataset": "EGA", "dbgap": "dbGaP"}

def get_json(url, tries=5):
    for a in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r: return json.load(r)
        except Exception as e:
            print("retry", a, e, url[:120], file=sys.stderr); time.sleep(3 * (a + 1))
    return None

db = sqlite3.connect(sys.argv[1])
db.executescript("""
DROP TABLE IF EXISTS data_links;
CREATE TABLE data_links (key TEXT, repository TEXT, status TEXT, accession TEXT, evidence TEXT);
""")
keys_by_pmcid = dict(db.execute("SELECT pmcid, key FROM papers WHERE pmcid IS NOT NULL"))
keys_by_pmid = dict(db.execute("SELECT pmid, key FROM papers WHERE pmid IS NOT NULL"))
keys_by_id = {r[0]: r[1] for r in db.execute("SELECT source||':'||id, key FROM papers")}

# 1. Accessions extraites du texte intégral
def annot(batch):
    url = ANNOT + "?" + urllib.parse.urlencode({"articleIds": ",".join("PMC:" + p for p in batch),
                                                 "type": "Accession Numbers", "format": "JSON"})
    return get_json(url) or []
pmcids = list(keys_by_pmcid); batches = [pmcids[i:i + 8] for i in range(0, len(pmcids), 8)]
rows, seen_prefix = [], {}
with ThreadPoolExecutor(8) as ex:
    for n, res in enumerate(ex.map(annot, batches)):
        if n % 200 == 0: print(f"annotations {n}/{len(batches)}", file=sys.stderr)
        for art in res:
            key = keys_by_pmcid.get(art.get("pmcid") or ("PMC" + str(art.get("extId", ""))))
            if not key: continue
            for a in art.get("annotations", []):
                for t in a.get("tags", []):
                    pre = t["uri"].split("identifiers.org/")[-1].split(":")[0].split("/")[-1]
                    if pre == "doi":  # DOI cités en référence : ne garder que les dépôts de données
                        repo = next((v for k, v in DATA_DOI.items() if a["exact"].lower().startswith(k)), None)
                        if repo: rows.append((key, repo, "open", a["exact"], "text-mined"))
                        continue
                    seen_prefix[pre] = seen_prefix.get(pre, 0) + 1
                    if pre in ("ena.embl", "insdc.sra", "sra") and not ENA_OK.match(a["exact"]): continue
                    if pre in OPEN_URI: rows.append((key, OPEN_URI[pre], "open", a["exact"], "text-mined"))
                    elif pre in CONTROLLED_URI: rows.append((key, CONTROLLED_URI[pre], "controlled", a["exact"], "text-mined"))
db.executemany("INSERT INTO data_links VALUES (?,?,?,?,?)", rows); db.commit()
print("préfixes vus:", sorted(seen_prefix.items(), key=lambda x: -x[1])[:25], file=sys.stderr)

# 2. Section Data availability
for term, (repo, status) in DA_TERMS.items():
    q = f"({UNION}) AND DATA_AVAILABILITY:({term})"; cursor, n = "*", 0
    while True:
        d = get_json(EPMC + "?" + urllib.parse.urlencode({"query": q, "resultType": "idlist", "pageSize": 1000,
                                                          "cursorMark": cursor, "format": "json"}))
        res = d["resultList"]["result"]
        for r in res:
            key = keys_by_id.get(r["source"] + ":" + r["id"])
            if key: db.execute("INSERT INTO data_links VALUES (?,?,?,?,?)", (key, repo, status, None, "data-availability")); n += 1
        if not res or d.get("nextCursorMark") in (None, cursor): break
        cursor = d["nextCursorMark"]
    print(f"DA {repo}: {n}", file=sys.stderr); db.commit()

# 3. GEO -> PubMed (séries spatiales qui citent un article)
term = ('(xenium OR visium OR merfish OR merscope OR cosmx OR geomx OR "stereo-seq" OR "slide-seq" OR seqfish '
        'OR "spatial transcriptomics" OR "spatial transcriptomic" OR "spatially resolved") AND gse[ETYP]')
d = get_json(EUTILS + "esearch.fcgi?" + urllib.parse.urlencode({"db": "gds", "term": term, "retmax": 100000, "retmode": "json"}))
uids = d["esearchresult"]["idlist"]; print("GEO séries:", len(uids), file=sys.stderr)
db.executescript("DROP TABLE IF EXISTS geo_series; CREATE TABLE geo_series (gse TEXT, title TEXT, pmids TEXT, suppfile TEXT, n_samples INTEGER, pdat TEXT, ftp TEXT);")
for i in range(0, len(uids), 200):
    s = get_json(EUTILS + "esummary.fcgi?" + urllib.parse.urlencode({"db": "gds", "id": ",".join(uids[i:i + 200]), "retmode": "json"}))
    time.sleep(0.4)
    for uid in s["result"]["uids"]:
        g = s["result"][uid]; pmids = [str(p) for p in g.get("pubmedids", [])]
        db.execute("INSERT INTO geo_series VALUES (?,?,?,?,?,?,?)", (g["accession"], g["title"], ",".join(pmids),
                   g.get("suppfile"), g.get("n_samples"), g.get("pdat"), g.get("ftplink")))
        for p in pmids:
            if p in keys_by_pmid:
                db.execute("INSERT INTO data_links VALUES (?,?,?,?,?)", (keys_by_pmid[p], "GEO", "open", g["accession"], "geo-reverse-link"))
db.commit()

# 4. Synthèse
db.executescript("""
DROP VIEW IF EXISTS paper_data; DROP VIEW IF EXISTS open_data_papers;
CREATE VIEW paper_data AS
SELECT p.key, max(d.status='open') AS has_open_data, max(d.status='controlled') AS has_controlled_data,
       max(d.status='on_request') AS data_on_request,
       group_concat(DISTINCT CASE WHEN d.status='open' THEN d.repository END) AS open_repositories,
       group_concat(DISTINCT CASE WHEN d.status='open' THEN d.accession END) AS open_accessions
FROM papers p LEFT JOIN data_links d ON d.key = p.key GROUP BY p.key;
CREATE VIEW open_data_papers AS
SELECT p.*, pd.open_repositories, pd.open_accessions, pd.has_controlled_data,
       (SELECT group_concat(platform) FROM paper_platforms pp WHERE pp.key = p.key) AS platforms
FROM papers p JOIN paper_data pd ON pd.key = p.key WHERE pd.has_open_data = 1;
""")
