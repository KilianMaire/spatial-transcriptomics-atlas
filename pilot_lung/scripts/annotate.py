"""Transfert de labels HLCA -> cellules Xenium/CosMx, un classifieur par panel de gènes.
Écrit annotated/cells.parquet : une ligne par cellule (échantillon, x/y µm, labels HLCA niveau 3 et fin, CL, probabilité).
Usage : annotate.py <pilot_dir> [max_cellules_par_label_ref]"""
import glob, os, sys
import anndata as ad, numpy as np, pandas as pd, scanpy as sc, scipy.sparse as sp
from sklearn.linear_model import LogisticRegression

ROOT = sys.argv[1]; PER = int(sys.argv[2]) if len(sys.argv) > 2 else 300
OUT = f"{ROOT}/annotated"; os.makedirs(OUT, exist_ok=True)
CTRL = r"^(NegControl|BLANK|Unassigned|Deprecated|antisense|NegPrb|Negative|SystemControl|FalseCode|intergenic)"

ref = ad.read_h5ad(f"{ROOT}/ref/hlca_core.h5ad", backed="r")
obs = ref.obs[["ann_level_3", "ann_finest_level", "cell_type", "cell_type_ontology_term_id"]].astype(str)
rng = np.random.default_rng(0)
idx = np.sort(np.concatenate([rng.choice(np.where(obs.ann_finest_level.values == l)[0], min(PER, n), replace=False)
                              for l, n in obs.ann_finest_level.value_counts().items()]))
sub = ref[idx].to_memory()
src = sub.raw if sub.raw is not None else sub  # CELLxGENE : comptes bruts dans .raw
R = ad.AnnData(X=sp.csr_matrix(src.X), obs=obs.iloc[idx].copy(), var=pd.DataFrame(index=src.var["feature_name"].astype(str).values))
R.var_names_make_unique()
# niveau fin -> CL le plus fréquent (pour l'export ontologique)
fine2cl = obs.groupby("ann_finest_level")[["cell_type", "cell_type_ontology_term_id"]].agg(lambda s: s.value_counts().index[0])
fine2l3 = obs.groupby("ann_finest_level")["ann_level_3"].agg(lambda s: s.value_counts().index[0])
print(f"référence : {R.n_obs} cellules, {R.obs.ann_finest_level.nunique()} labels fins", flush=True)

def prep(X):  # normalisation sur les gènes du panel, puis log et z-score par gène dans le jeu
    X = sp.csr_matrix(X, dtype=np.float32)
    tot = np.asarray(X.sum(1)).ravel(); tot[tot == 0] = 1
    X = sp.diags(1 / tot) @ X * 100.0  # échelle commune quelle que soit la taille du panel
    X = np.log1p(X.toarray())
    return (X - X.mean(0)) / (X.std(0) + 1e-6)

models, rows = {}, []
samples = pd.read_csv(f"{ROOT}/harmonized/samples.tsv", sep="\t")
samples = samples[(samples.status == "ok") & samples.platform.isin(["Xenium", "CosMx"]) & (samples.spatial != "none")]
for s in samples.itertuples():
    a = ad.read_h5ad(f"{ROOT}/harmonized/{s.sample}.h5ad")
    genes = [g for g in a.var_names if not pd.Series([g]).str.contains(CTRL, case=False).iloc[0]]
    shared = tuple(sorted(set(genes) & set(R.var_names)))
    if len(shared) < 50:
        print("trop peu de gènes communs", s.sample, len(shared), flush=True); continue
    if shared not in models:
        clf = LogisticRegression(max_iter=300, C=0.5, n_jobs=-1)
        clf.fit(prep(R[:, list(shared)].X), R.obs.ann_finest_level.values)
        models[shared] = clf
        print(f"modèle panel {len(shared)} gènes (n°{len(models)})", flush=True)
    clf = models[shared]
    keep = np.asarray(a[:, list(shared)].X.sum(1)).ravel() >= 10  # cellules trop pauvres : non annotées
    P = np.zeros((a.n_obs, len(clf.classes_)), np.float32)
    for i in range(0, a.n_obs, 200_000):
        sl = slice(i, i + 200_000)
        P[sl] = clf.predict_proba(prep(a[sl, list(shared)].X))
    fine = clf.classes_[P.argmax(1)]
    df = pd.DataFrame({"cell_id": a.obs_names.astype(str), "sample_id": s.sample, "study_key": s.key, "platform": s.platform,
                       "x_um": a.obsm["spatial"][:, 0], "y_um": a.obsm["spatial"][:, 1], "n_genes_panel": len(shared),
                       "total_counts": np.asarray(a.X.sum(1)).ravel(),
                       "hlca_fine": np.where(keep, fine, "unassigned"), "prob": np.where(keep, P.max(1), np.nan)})
    df["hlca_level3"] = df.hlca_fine.map(fine2l3).fillna("unassigned")
    df["cell_type"] = df.hlca_fine.map(fine2cl.cell_type).fillna("unknown")
    df["cell_type_ontology_term_id"] = df.hlca_fine.map(fine2cl.cell_type_ontology_term_id).fillna("unknown")
    rows.append(df); print(f"ok {s.sample} {a.n_obs} cellules, {len(shared)} gènes, prob méd {np.nanmedian(df.prob):.2f}", flush=True)
cells = pd.concat(rows, ignore_index=True)
cells.to_parquet(f"{OUT}/cells.parquet", index=False)
print("TOTAL", len(cells), "cellules,", cells.sample_id.nunique(), "échantillons")
