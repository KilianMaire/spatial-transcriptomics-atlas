"""Référence HLCA + cellules tumorales LuCA (cell_type_tumor 'Tumor cells *') -> réannote les échantillons de cancer.
Les poumons normaux sont annotés aussi, comme témoin négatif (taux de 'tumorales' attendu ~0), sans remplacer leurs labels.
Écrit annotated/cells.parquet (colonnes reference, tumor_prob) et annotated/tumor_control.tsv. Usage : annotate_tumor.py <pilot_dir>"""
import os, sys
import anndata as ad, numpy as np, pandas as pd, scipy.sparse as sp
from sklearn.linear_model import LogisticRegression

ROOT = sys.argv[1]; PER = 300; rng = np.random.default_rng(0)
CTRL = r"^(NegControl|BLANK|Unassigned|Deprecated|antisense|NegPrb|Negative|SystemControl|FalseCode|intergenic)"
CANCER = {"lung adenocarcinoma", "non-small cell lung carcinoma", "squamous cell lung carcinoma", "lung cancer", "pleural mesothelioma"}

def sample_ref(path, label_col, keep=None):
    r = ad.read_h5ad(path, backed="r"); lab = r.obs[label_col].astype(str)
    if keep is not None: lab = lab[keep(lab)]
    pos = {n: i for i, n in enumerate(r.obs_names)}
    idx = np.sort(np.concatenate([rng.choice([pos[x] for x in lab.index[lab == l]], min(PER, n), replace=False)
                                  for l, n in lab.value_counts().items()]))
    sub = r[idx].to_memory(); src = sub.raw if sub.raw is not None else sub
    a = ad.AnnData(X=sp.csr_matrix(src.X), var=pd.DataFrame(index=src.var["feature_name"].astype(str).values))
    a.obs_names = sub.obs_names; a.obs["label"] = r.obs[label_col].astype(str).iloc[idx].values
    a.var_names_make_unique(); return a

hlca = sample_ref(f"{ROOT}/ref/hlca_core.h5ad", "ann_finest_level")
luca = sample_ref(f"{ROOT}/ref/luca_core.h5ad", "cell_type_tumor", keep=lambda s: s.str.startswith("Tumor cells"))
R = ad.concat([hlca, luca], join="inner"); R.obs_names_make_unique()
print(f"référence : {hlca.n_obs} HLCA + {luca.n_obs} tumorales LuCA, {R.n_vars} gènes communs", flush=True)

def prep(X):
    X = sp.csr_matrix(X, dtype=np.float32); tot = np.asarray(X.sum(1)).ravel(); tot[tot == 0] = 1
    X = np.log1p((sp.diags(1 / tot) @ X * 100.0).toarray()); return (X - X.mean(0)) / (X.std(0) + 1e-6)

cells = pd.read_parquet(f"{ROOT}/annotated/cells_hlca_only.parquet")
if "reference" not in cells: cells["reference"] = "HLCA"; cells["tumor_prob"] = np.nan
meta = pd.read_csv(f"{ROOT}/annotated/samples_meta.tsv", sep="\t").set_index("sample")
ho = ad.read_h5ad(f"{ROOT}/ref/hlca_core.h5ad", backed="r").obs[["ann_finest_level", "ann_level_3", "cell_type", "cell_type_ontology_term_id"]].astype(str)
top = lambda c: ho.groupby("ann_finest_level")[c].agg(lambda s: s.value_counts().index[0])
hl = pd.DataFrame({"hlca_level3": top("ann_level_3"), "cell_type": top("cell_type"), "cell_type_ontology_term_id": top("cell_type_ontology_term_id")})
models, ctrl = {}, []
for sid in cells.sample_id.unique():
    m = meta.loc[sid]
    if not m.include: continue
    dis = set(str(m.disease).split("; "))
    cancer, normal = bool(dis & CANCER), dis == {"normal"}
    if not (cancer or normal): continue
    a = ad.read_h5ad(f"{ROOT}/harmonized/{sid}.h5ad")
    genes = a.var_names[~a.var_names.str.contains(CTRL, case=False)]
    shared = tuple(sorted(set(genes) & set(R.var_names)))
    if shared not in models:
        models[shared] = LogisticRegression(max_iter=300, C=0.5, n_jobs=-1).fit(prep(R[:, list(shared)].X), R.obs.label.values)
        print(f"modèle panel {len(shared)} gènes", flush=True)
    clf = models[shared]; tum = np.array([c.startswith("Tumor cells") for c in clf.classes_])
    P = np.vstack([clf.predict_proba(prep(a[i:i + 200_000, list(shared)].X)) for i in range(0, a.n_obs, 200_000)])
    lab = clf.classes_[P.argmax(1)]; tprob = P[:, tum].sum(1)
    rows = cells.index[cells.sample_id == sid]
    order = pd.Series(np.arange(a.n_obs), index=a.obs_names.astype(str)).reindex(cells.loc[rows, "cell_id"]).values
    lab, tprob, pmax = lab[order], tprob[order], P.max(1)[order]
    assigned = (cells.loc[rows, "hlca_fine"] != "unassigned").values
    ctrl.append(dict(sample=sid, platform=m.platform, disease=m.disease, n=int(assigned.sum()),
                     tumor_frac=float((np.char.startswith(lab.astype(str), "Tumor cells") & assigned).sum() / max(assigned.sum(), 1))))
    cells.loc[rows, "tumor_prob"] = np.where(assigned, tprob, np.nan)  # aussi pour les témoins normaux (labels inchangés)
    if cancer:
        is_t = np.char.startswith(lab.astype(str), "Tumor cells") & assigned
        new_fine = np.where(assigned, lab, "unassigned")
        cells.loc[rows, "hlca_fine"] = new_fine
        cells.loc[rows, "prob"] = np.where(assigned, pmax, np.nan)
        cells.loc[rows, "hlca_level3"] = np.where(is_t, "Tumor cells", pd.Series(new_fine).map(hl.hlca_level3).fillna("unassigned").values)
        cells.loc[rows, "cell_type"] = np.where(is_t, "malignant cell", pd.Series(new_fine).map(hl.cell_type).fillna("unknown").values)
        cells.loc[rows, "cell_type_ontology_term_id"] = np.where(is_t, "CL:0001064", pd.Series(new_fine).map(hl.cell_type_ontology_term_id).fillna("unknown").values)
        cells.loc[rows, "reference"] = "HLCA+LuCA"
    print(f"{'cancer' if cancer else 'témoin'} {sid} {m.disease}: {ctrl[-1]['tumor_frac']:.1%} tumorales", flush=True)
pd.DataFrame(ctrl).to_csv(f"{ROOT}/annotated/tumor_control.tsv", sep="\t", index=False)
cells.to_parquet(f"{ROOT}/annotated/cells.parquet", index=False)
print("FIN")
