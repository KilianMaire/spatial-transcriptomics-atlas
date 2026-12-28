"""Charge les fiches des agents dans spatial.db : tables atlas_*, vues par tissu et plateforme.

Usage : load_atlas.py spatial.db <dossier_out> [<dossier_out> ...]
Accepte les fiches Xenium (v1, champs xenium_*) et toutes plateformes (v2, champs spatial_*).
"""
import glob, json, re, sqlite3, sys

db = sqlite3.connect(sys.argv[1])
db.executescript("""
DROP TABLE IF EXISTS atlas_papers; DROP TABLE IF EXISTS atlas_tissues; DROP TABLE IF EXISTS atlas_species;
DROP TABLE IF EXISTS atlas_data_links; DROP TABLE IF EXISTS atlas_platforms;
CREATE TABLE atlas_papers (key TEXT PRIMARY KEY, study_id TEXT, main_platform TEXT, platforms_used TEXT,
  resolution TEXT, panel TEXT, n_sections INTEGER, spatial_used_for_real INTEGER, spatial_data_origin TEXT,
  own_spatial_data_deposited TEXT, tissue TEXT, tissue_detail TEXT, condition TEXT, disease_detail TEXT,
  sample_type TEXT, sample_prep TEXT, other_platforms TEXT, reused_datasets TEXT, confidence TEXT,
  notes TEXT, source TEXT);
CREATE TABLE atlas_platforms (key TEXT, platform TEXT, PRIMARY KEY (key, platform));
CREATE TABLE atlas_tissues (key TEXT, tissue TEXT, PRIMARY KEY (key, tissue));
CREATE TABLE atlas_species (key TEXT, species TEXT, PRIMARY KEY (key, species));
CREATE TABLE atlas_data_links (key TEXT, repo TEXT, accession TEXT, url TEXT, content TEXT, verified INTEGER);
""")
lst = lambda v: v if isinstance(v, list) else ([] if v is None else [v])
CONTENT = {"xenium_raw": "spatial_raw", "xenium_processed": "spatial_processed"}
n = bad = 0
for d_out in sys.argv[2:]:
    for f in sorted(glob.glob(d_out + "/batch_*.jsonl")):
        for line in open(f):
            if not line.strip(): continue
            try: d = json.loads(line)
            except json.JSONDecodeError: bad += 1; continue
            k = d.get("key")
            if not k: bad += 1; continue
            n += 1
            if "xenium_used_for_real" in d:  # fiche v1 (Xenium)
                used = bool(d.get("xenium_used_for_real"))
                plats = ["Xenium"] if used else []
                row = ("Xenium" if used else None, plats, "subcellular" if used else None, d.get("xenium_panel"),
                       d.get("n_xenium_sections"), used, d.get("xenium_data_origin"),
                       d.get("own_xenium_data_deposited"), "xenium_v1")
            else:  # fiche v2
                plats = [str(p) for p in lst(d.get("platforms_used"))]
                row = (d.get("main_platform"), plats, d.get("resolution"), d.get("panel"), d.get("n_sections"),
                       bool(d.get("spatial_used_for_real")), d.get("spatial_data_origin"),
                       d.get("own_spatial_data_deposited"), "all_v2")
            main, plats, res, panel, nsec, used, origin, dep, src = row
            if not isinstance(nsec, int): nsec = None
            # une fiche d'un dossier plus tardif (relecture) remplace entièrement la précédente
            for t in ("atlas_platforms", "atlas_tissues", "atlas_species", "atlas_data_links"):
                db.execute(f"DELETE FROM {t} WHERE key = ?", (k,))
            db.execute("INSERT OR REPLACE INTO atlas_papers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                k, None, main, "; ".join(plats), res, panel, nsec, int(used), origin, dep, d.get("tissue"),
                d.get("tissue_detail"), d.get("condition"), d.get("disease_detail"), d.get("sample_type"),
                d.get("sample_prep"), "; ".join(map(str, lst(d.get("other_platforms")))),
                "; ".join(map(str, lst(d.get("reused_datasets")))), d.get("confidence"), d.get("notes"), src))
            db.execute("DELETE FROM atlas_platforms WHERE key=?", (k,))
            db.execute("DELETE FROM atlas_tissues WHERE key=?", (k,))
            db.execute("DELETE FROM atlas_species WHERE key=?", (k,))
            db.execute("DELETE FROM atlas_data_links WHERE key=?", (k,))
            for p in plats: db.execute("INSERT OR IGNORE INTO atlas_platforms VALUES (?,?)", (k, p))
            for t in set(lst(d.get("tissues_all")) + lst(d.get("tissue"))):
                db.execute("INSERT OR IGNORE INTO atlas_tissues VALUES (?,?)", (k, t))
            for s in lst(d.get("species")):
                for s2 in str(s).replace("other:", "").split(","):
                    db.execute("INSERT OR IGNORE INTO atlas_species VALUES (?,?)", (k, s2.strip().lower()))
            for l in lst(d.get("data_links")):
                if isinstance(l, dict):
                    db.execute("INSERT INTO atlas_data_links VALUES (?,?,?,?,?,?)", (k, l.get("repo"), l.get("accession"),
                               l.get("url"), CONTENT.get(l.get("content"), l.get("content")), int(bool(l.get("verified")))))

# Regroupement en études : même titre normalisé ou même accession de dépôt spatial (preprint + version publiée)
parent = {}
def find(x):
    while parent.setdefault(x, x) != x: x = parent[x]
    return x
def union(a, b): parent[find(a)] = find(b)
# regroupements déjà publiés (même identifiant STA) : conservés tels quels
if db.execute("SELECT 1 FROM sqlite_master WHERE name = 'atlas_ids'").fetchone():
    published = {}
    for key, sta in db.execute("SELECT i.key, i.sta FROM atlas_ids i JOIN atlas_papers USING (key)"):
        union(key, published.setdefault(sta, key))
first = {}
preprint = dict(db.execute("SELECT key, is_preprint FROM papers"))
for key, title in db.execute("SELECT a.key, p.title FROM atlas_papers a JOIN papers p USING (key)"):
    find(key)
    t = re.sub(r"[^a-z0-9]", "", (title or "").lower())[:120]
    if t: union(key, first.setdefault("t:" + t, key))
# accession partagée : seulement entre études qui déclarent des données propres, et pour relier un preprint à sa version
# (un article qui réutilise le dépôt d'un autre ne doit pas être fondu avec lui)
for key, acc in db.execute("""SELECT l.key, l.accession FROM atlas_data_links l JOIN atlas_papers a USING (key) JOIN papers p USING (key)
        WHERE l.accession IS NOT NULL AND l.content LIKE 'spatial%' AND a.spatial_data_origin IN ('own','both')
        ORDER BY p.is_preprint, l.key"""):
    other = first.setdefault("a:" + acc.strip().upper(), key)
    if preprint.get(key) or preprint.get(other): union(key, other)
# preprint -> version publiée signalée par bioRxiv/medRxiv (scripts/preprints.py), même si le titre a changé
if db.execute("SELECT 1 FROM sqlite_master WHERE name = 'preprint_status'").fetchone():
    for pre_key, pub_key in db.execute("""SELECT s.key, p.key FROM preprint_status s
            JOIN papers p ON lower(p.doi) = lower(s.published_doi)
            WHERE s.key IN (SELECT key FROM atlas_papers) AND p.key IN (SELECT key FROM atlas_papers)"""):
        union(pre_key, pub_key)
groups = {}
for (k,) in db.execute("SELECT key FROM atlas_papers"): groups.setdefault(find(k), []).append(k)
pre = dict(db.execute("SELECT key, is_preprint FROM papers"))
for members in groups.values():
    rep = sorted(members, key=lambda k: (pre.get(k, 1), k))[0]
    db.executemany("UPDATE atlas_papers SET study_id=? WHERE key=?", [(rep, k) for k in members])

db.executescript("""
DROP VIEW IF EXISTS atlas; DROP VIEW IF EXISTS atlas_downloadable; DROP VIEW IF EXISTS atlas_studies_downloadable;
DROP VIEW IF EXISTS atlas_by_tissue; DROP VIEW IF EXISTS atlas_by_tissue_platform;
CREATE VIEW atlas AS
SELECT a.*, p.title, p.doi, p.pmid, p.pmcid, p.journal, p.year, p.is_preprint,
  (SELECT group_concat(species, ', ') FROM atlas_species s WHERE s.key = a.key) AS species,
  (SELECT group_concat(tissue, ', ') FROM atlas_tissues t WHERE t.key = a.key) AS tissues_all,
  (SELECT group_concat(coalesce(url, accession), ' ') FROM atlas_data_links l
     WHERE l.key = a.key AND l.content LIKE 'spatial%') AS spatial_download
FROM atlas_papers a JOIN papers p USING (key);
CREATE VIEW atlas_downloadable AS
SELECT * FROM atlas WHERE spatial_used_for_real = 1 AND spatial_data_origin IN ('own', 'both')
  AND own_spatial_data_deposited IN ('yes', 'processed_only');
CREATE VIEW atlas_studies_downloadable AS
SELECT * FROM atlas_downloadable d WHERE d.key = d.study_id
   OR NOT EXISTS (SELECT 1 FROM atlas_downloadable d2 WHERE d2.study_id = d.study_id AND d2.key = d2.study_id)
      AND d.key = (SELECT min(d3.key) FROM atlas_downloadable d3 WHERE d3.study_id = d.study_id);
CREATE VIEW atlas_by_tissue AS
SELECT t.tissue, count(DISTINCT a.study_id) AS studies,
  count(DISTINCT CASE WHEN a.spatial_used_for_real = 1 THEN a.study_id END) AS using_spatial,
  count(DISTINCT CASE WHEN a.spatial_data_origin IN ('own','both') THEN a.study_id END) AS own_data,
  count(DISTINCT CASE WHEN a.own_spatial_data_deposited = 'yes' AND a.spatial_data_origin IN ('own','both') THEN a.study_id END) AS raw_downloadable,
  count(DISTINCT CASE WHEN a.own_spatial_data_deposited = 'processed_only' AND a.spatial_data_origin IN ('own','both') THEN a.study_id END) AS processed_only
FROM atlas_tissues t JOIN atlas_papers a USING (key) GROUP BY t.tissue ORDER BY raw_downloadable DESC, studies DESC;
CREATE VIEW atlas_by_tissue_platform AS
SELECT t.tissue, p.platform, count(DISTINCT a.study_id) AS downloadable_studies
FROM atlas_downloadable a JOIN atlas_tissues t USING (key) JOIN atlas_platforms p USING (key)
GROUP BY 1, 2 ORDER BY 1, 3 DESC;
""")
db.commit()
print(f"{n} fiches chargées, {bad} lignes illisibles, {len(groups)} études")
