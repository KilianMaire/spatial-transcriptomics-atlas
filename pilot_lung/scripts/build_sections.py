"""Données du visualiseur « coupes réelles ». Chaque coupe Xenium/CosMx garde ses vraies coordonnées de cellules (µm) ;
seule sa position dans le poumon HRA (CC BY 4.0) est choisie, dans la région indiquée par l'échantillon.
Écrit viewer/data/sec/<i>.bin (coupe complète : float32 x, float32 y en µm centrés, uint8 type)
      viewer/data/tiles_<groupe>.bin (≤ MAXT cellules par coupe : float32 dx, dy en µm, uint8 type, uint16 coupe)
      viewer/data/sections.json (coupes : centre 3D, groupe, région, étude, taille…).
Usage : build_sections.py <pilot_dir>"""
import json, os, re, sqlite3, sys
import numpy as np, pandas as pd, trimesh

ROOT = sys.argv[1]; MAXT = 12_000
OUT = f"{ROOT}/viewer/data"; os.makedirs(f"{OUT}/sec", exist_ok=True)
rng = np.random.default_rng(1)

meshes = {g.metadata["name"]: g for g in trimesh.load(f"{ROOT}/ref/hra/vh_m_lung.glb").dump(concatenate=False)}
LOBES = {
    "LUL": ["left_apical", "left_anterior_", "left_posterior_bronchopulmonary", "left_lingula_superior", "left_lingula_inferior"],
    "LLL": ["left_superior_bronchopulmonary", "left_anterior_basal", "left_lateral_basal", "left_medial_basal", "left_posetrior_basal"],
    "RUL": ["right_apical", "right_posterior_bronchopulmonary", "right_anterior_bronchopulmonary"],
    "RML": ["right_lateral_bronchopulmonary", "right_medial_bronchopulmonary"],
    "RLL": ["right_superior_bronchopulmonary", "right_anterior_basal_bronchopulmonary", "right_lateral_basal_bronchopulmonary",
            "right_medial_basal_bronchopulmonary", "right_posterior_basal_bronchopulmonary"],
}
seg = {n: m for n, m in meshes.items() if "bronchopulmonary_segment" in n}
lobe_of = {n: next(l for l, keys in LOBES.items() if any(k in n for k in keys)) for n in seg}
hull = {n: m.convex_hull for n, m in seg.items()}
bronchi = trimesh.util.concatenate([m for n, m in meshes.items() if ("bronch" in n or n.endswith("_basal")) and "segment" not in n and "cartilage" not in n])
shell = trimesh.util.concatenate(list(seg.values()))

def point_in(names):
    h = hull[rng.choice(names)]
    while True:
        c = rng.uniform(h.bounds[0], h.bounds[1], (64, 3)); c = c[h.contains(c)]
        if len(c): return c[0]

def place(region):
    if region == "airway": return trimesh.sample.sample_surface(bronchi, 1, seed=int(rng.integers(1e9)))[0][0]
    if region == "pleura":  # face externe : point de surface le plus en avant/sur le côté parmi quelques tirages
        p = trimesh.sample.sample_surface(shell, 400, seed=int(rng.integers(1e9)))[0]
        return p[np.argmax(np.abs(p[:, 0] - shell.centroid[0]) + 0.3 * p[:, 2])]
    if region.startswith("lobe:"): return point_in([n for n, l in lobe_of.items() if l == region[5:]])
    return point_in(list(seg))

meta = pd.read_csv(f"{ROOT}/annotated/samples_meta.tsv", sep="\t")
meta = meta[meta.include & meta.platform.isin(["Xenium", "CosMx"])].copy()
GROUP = {"normal": "normal", "chronic obstructive pulmonary disease": "copd", "idiopathic pulmonary fibrosis": "ipf",
         "COVID-19": "covid", "lung adenocarcinoma": "luad", "non-small cell lung carcinoma": "nsclc",
         "pleural mesothelioma": "mesothelioma", "asthma": "asthma", "asthma; normal": "asthma"}
meta["group"] = meta.disease.map(GROUP)
meta["lobe"] = meta.sample_text.str.extract(r"lung lobe: (\w+)", flags=re.I)[0]
meta["histo"] = meta.sample_text.str.extract(r"core histology: (\w+)", flags=re.I)[0]
airway = meta.sample_text.str.contains(r"bronch|airway|endobronch|trachea", case=False)
meta["region"] = np.select([meta.group.eq("mesothelioma"), airway, meta.lobe.notna()],
                           ["pleura", "airway", "lobe:" + meta.lobe.fillna("")], "parenchyma")
papers = pd.read_sql("select key, title, doi, year from papers", sqlite3.connect(f"{ROOT}/../data/spatial.db")).set_index("key")

cells = pd.read_parquet(f"{ROOT}/annotated/cells.parquet", columns=["sample_id", "x_um", "y_um", "hlca_level3"])
types = sorted(t for t in cells.hlca_level3.unique() if t != "unassigned") + ["unassigned"]
tix = {t: i for i, t in enumerate(types)}
sections, tiles = [], {}
for i, r in enumerate(meta.itertuples()):
    c = cells[cells.sample_id == r.sample]
    xy = c[["x_um", "y_um"]].to_numpy(np.float32); ok = np.isfinite(xy).all(1); xy, t = xy[ok], c.hlca_level3.values[ok]
    if not len(xy): continue
    lo, hi = np.percentile(xy, 0.5, 0), np.percentile(xy, 99.5, 0); mid = (lo + hi) / 2; xy = xy - mid
    ti = np.array([tix[x] for x in t], np.uint8)
    with open(f"{OUT}/sec/{i}.bin", "wb") as f: f.write(xy[:, 0].tobytes()); f.write(xy[:, 1].tobytes()); f.write(ti.tobytes())
    k = np.sort(rng.choice(len(xy), min(MAXT, len(xy)), replace=False))
    tiles.setdefault(r.group, []).append((xy[k], ti[k], i))
    p = papers.loc[r.key] if r.key in papers.index else None
    sections.append(dict(i=i, id=r.sample, group=r.group, region=r.region, histo=None if pd.isna(r.histo) else r.histo,
                         platform=r.platform, disease=r.disease, study=r.key, n=int(len(xy)),
                         w_um=float(hi[0] - lo[0]), mid=[float(mid[0]), float(mid[1])], h_um=float(hi[1] - lo[1]), center=[float(v) for v in place(r.region)],
                         title=None if p is None else p.title, doi=None if p is None else p.doi,
                         year=None if p is None or pd.isna(p.year) else int(p.year)))
    print(i, r.sample, r.group, r.region, len(xy), flush=True)
for g, lst in tiles.items():
    xy = np.vstack([a for a, _, _ in lst]); t = np.concatenate([b for _, b, _ in lst]); s = np.concatenate([np.full(len(b), i, np.uint16) for _, b, i in lst])
    with open(f"{OUT}/tiles_{g}.bin", "wb") as f: f.write(xy[:, 0].tobytes()); f.write(xy[:, 1].tobytes()); f.write(t.tobytes()); f.write(s.tobytes())
json.dump(dict(types=types, sections=sections, counts={g: int(sum(len(b) for _, b, _ in l)) for g, l in tiles.items()}),
          open(f"{OUT}/sections.json", "w"))
print("FIN", len(sections), "coupes")
