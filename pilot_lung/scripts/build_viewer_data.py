"""Données du visualiseur « poumon peuplé » : pour chaque groupe de maladie, N cellules réelles (type HLCA, échantillon)
placées à des positions 3D synthétiques dans la région anatomique du poumon de référence HRA (CC BY 4.0) que leur
échantillon indique (lobe, bronche, plèvre, sinon parenchyme). Composition réelle, positions 3D inventées.
Écrit viewer/data/<groupe>.bin (float32 xyz, uint8 type, uint16 échantillon) et viewer/data/meta.json.
Usage : build_viewer_data.py <pilot_dir> [points_par_groupe]"""
import json, os, re, sqlite3, sys
import numpy as np, pandas as pd, trimesh

ROOT = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 150_000
OUT = f"{ROOT}/viewer/data"; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(0)

# --- géométrie : segments par lobe, bronches, surface pleurale (coordonnées monde du GLB, en mètres)
meshes = {}
for g in trimesh.load(f"{ROOT}/ref/hra/vh_m_lung.glb").dump(concatenate=False):
    meshes[g.metadata.get("name") or g.metadata.get("node")] = g
LOBES = {
    "LUL": ["left_apical", "left_anterior_", "left_posterior_bronchopulmonary", "left_lingula_superior", "left_lingula_inferior"],
    "LLL": ["left_superior_bronchopulmonary", "left_anterior_basal", "left_lateral_basal", "left_medial_basal", "left_posetrior_basal"],
    "RUL": ["right_apical", "right_posterior_bronchopulmonary", "right_anterior_bronchopulmonary"],
    "RML": ["right_lateral_bronchopulmonary", "right_medial_bronchopulmonary"],
    "RLL": ["right_superior_bronchopulmonary", "right_anterior_basal_bronchopulmonary", "right_lateral_basal_bronchopulmonary",
            "right_medial_basal_bronchopulmonary", "right_posterior_basal_bronchopulmonary"],
}
seg = {n: m for n, m in meshes.items() if "bronchopulmonary_segment" in n}
bronchi = {n: m for n, m in meshes.items() if ("bronch" in n or n.endswith("_basal")) and "segment" not in n and "cartilage" not in n}
lobe_of = {n: next((l for l, keys in LOBES.items() if any(k in n for k in keys)), None) for n in seg}
assert all(lobe_of.values()), [n for n, l in lobe_of.items() if not l]
hull = {n: m.convex_hull for n, m in seg.items()}

def in_segments(names, k):  # points dans l'enveloppe convexe des segments, pondérés par volume
    vol = np.array([hull[n].volume for n in names]); pick = rng.choice(len(names), k, p=vol / vol.sum())
    pts = np.zeros((k, 3))
    for i, n in enumerate(names):
        idx = np.where(pick == i)[0]; h = hull[n]; got = []
        while sum(len(x) for x in got) < len(idx):
            c = rng.uniform(h.bounds[0], h.bounds[1], (len(idx) * 3, 3)); got.append(c[h.contains(c)])
        pts[idx] = np.vstack(got)[: len(idx)]
    return pts

def on_surface(ms, k, jitter=0.0015):
    m = trimesh.util.concatenate(list(ms)); p, _ = trimesh.sample.sample_surface(m, k, seed=int(rng.integers(1e9)))
    return p + rng.normal(0, jitter, p.shape)

lung_hull = {s: trimesh.util.concatenate([m for n, m in seg.items() if n.startswith(f"VH_M_{s}")]).convex_hull for s in ("left", "right")}
def pleura(k):  # surface des segments proche de l'enveloppe du poumon entier
    out = []
    while sum(len(x) for x in out) < k:
        p = on_surface(seg.values(), k * 4, jitter=0.0008)
        d = np.minimum(*[np.abs(trimesh.proximity.signed_distance(lung_hull[s], p)) for s in ("left", "right")])
        out.append(p[d < 0.006])
    return np.vstack(out)[:k]

# --- échantillons -> groupe et région
meta = pd.read_csv(f"{ROOT}/annotated/samples_meta.tsv", sep="\t")
meta = meta[meta.include & meta.platform.isin(["Xenium", "CosMx"])].copy()
GROUP = {"normal": "normal", "chronic obstructive pulmonary disease": "copd", "idiopathic pulmonary fibrosis": "ipf",
         "COVID-19": "covid", "lung adenocarcinoma": "luad", "non-small cell lung carcinoma": "nsclc",
         "pleural mesothelioma": "mesothelioma", "asthma": "asthma", "asthma; normal": "asthma"}
meta["group"] = meta.disease.map(GROUP)
meta["lobe"] = meta.sample_text.str.extract(r"lung lobe: (\w+)", flags=re.I)[0]
airway = meta.sample_text.str.contains(r"bronch|airway|endobronch|trachea", case=False)
meta["region"] = np.select([meta.group.eq("mesothelioma"), airway, meta.lobe.notna()],
                           ["pleura", "airway", "lobe:" + meta.lobe.fillna("")], "parenchyma")
db = sqlite3.connect(f"{ROOT}/../data/spatial.db")
papers = pd.read_sql("select key, title, doi, year, journal from papers", db).set_index("key")

cells = pd.read_parquet(f"{ROOT}/annotated/cells.parquet", columns=["sample_id", "hlca_level3", "prob"])
cells = cells[cells.hlca_level3.ne("unassigned") & cells.sample_id.isin(meta["sample"])]
types = sorted(cells.hlca_level3.unique()); tix = {t: i for i, t in enumerate(types)}
samples = meta["sample"].tolist(); six = {s: i for i, s in enumerate(samples)}
info = {"types": types, "groups": {}, "samples": [], "source": {
    "geometry": "HRA 3D Reference Object Library, VH male lung v1.3 (CC BY 4.0), https://humanatlas.io",
    "labels": "HLCA core (Sikkema et al. 2023), transfert par régression logistique par panel",
    "note": "Composition cellulaire réelle (cellules tirées des coupes) ; positions 3D synthétiques dans la région indiquée par l'échantillon."}}
for _, r in meta.iterrows():
    p = papers.loc[r.key] if r.key in papers.index else None
    info["samples"].append(dict(id=r["sample"], study=r.key, platform=r.platform, disease=r.disease, region=r.region,
                                n=int(r.n_obs), title=None if p is None else p.title, doi=None if p is None else p.doi,
                                year=None if p is None else int(p.year) if pd.notna(p.year) else None))
for grp, gm in meta.groupby("group"):
    c = cells[cells.sample_id.isin(gm["sample"])]
    k = min(N, len(c))
    # tirage équilibré entre échantillons (sinon une coupe de 3 M cellules écrase tout)
    w = 1 / c.groupby("sample_id").sample_id.transform("size").values
    pick = c.iloc[rng.choice(len(c), k, replace=False, p=w / w.sum())]
    reg = pick.sample_id.map(gm.set_index("sample").region).values
    xyz = np.zeros((k, 3), np.float32)
    for rg in np.unique(reg):
        idx = np.where(reg == rg)[0]
        if rg == "pleura": xyz[idx] = pleura(len(idx))
        elif rg == "airway": xyz[idx] = on_surface(bronchi.values(), len(idx))
        elif rg.startswith("lobe:"): xyz[idx] = in_segments([n for n, l in lobe_of.items() if l == rg[5:]], len(idx))
        else: xyz[idx] = in_segments(list(seg), len(idx))
    t = pick.hlca_level3.map(tix).values.astype(np.uint8); s = pick.sample_id.map(six).values.astype(np.uint16)
    with open(f"{OUT}/{grp}.bin", "wb") as f: f.write(xyz.tobytes()); f.write(t.tobytes()); f.write(s.tobytes())
    info["groups"][grp] = dict(n=int(k), n_cells_total=int(len(c)), n_samples=int(gm.shape[0]),
                               regions=pd.Series(reg).value_counts().to_dict(),
                               composition={types[i]: int(v) for i, v in zip(*np.unique(t, return_counts=True))})
    print(grp, k, "points sur", len(c), "cellules,", gm.shape[0], "échantillons", info["groups"][grp]["regions"], flush=True)
json.dump(info, open(f"{OUT}/meta.json", "w"))
