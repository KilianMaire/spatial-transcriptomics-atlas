"""Déconvolution des spots Visium : signatures HLCA niveau 3 (moyenne des comptes normalisés), NNLS par spot
sur les gènes marqueurs. Écrit annotated/spots.parquet (une ligne par spot : coordonnées, proportions par type).
Usage : deconvolve.py <pilot_dir>"""
import sys
import multiprocessing as mp
import anndata as ad, numpy as np, pandas as pd, scipy.sparse as sp
from scipy.optimize import nnls

ROOT = sys.argv[1]; rng = np.random.default_rng(0)
ref = ad.read_h5ad(f"{ROOT}/ref/hlca_core.h5ad", backed="r")
lab = ref.obs["ann_level_3"].astype(str)
lab = lab[~lab.isin(["None", "nan", "Unknown"])]
pos = pd.Series(np.arange(ref.n_obs), index=ref.obs_names)
idx = np.sort(np.concatenate([rng.choice(pos[lab.index[lab == l]].values, min(500, n), replace=False)
                              for l, n in lab.value_counts().items() if n >= 100]))
sub = ref[idx].to_memory(); X = sp.csr_matrix(sub.raw.X, dtype=np.float32)
genes = sub.raw.var["feature_name"].astype(str).values
X = sp.diags(1 / np.maximum(np.asarray(X.sum(1)).ravel(), 1)) @ X * 1e4
types = lab.loc[sub.obs_names].values
T = sorted(set(types))
S = np.vstack([np.asarray(X[types == t].mean(0)).ravel() for t in T])  # types x gènes, échelle « par 10 000 »
# marqueurs : 40 gènes par type, les plus spécifiques (rapport à la moyenne des autres types)
spec = np.log1p(S) - np.log1p((S.sum(0) - S) / (len(T) - 1))
import re
bad = np.array([bool(re.match(r"^(IG[HKL][VCDJ]?|JCHAIN|MT-|RP[SL]\d|HB[ABDGQEZM]\d?$|MALAT1|XIST)", x)) for x in genes])
spec[:, bad] = -np.inf  # gènes hyper-abondants (immunoglobulines, mitochondriaux, ribosomiques, hémoglobine) exclus
mk = sorted({g for i in range(len(T)) for g in np.argsort(-spec[i])[:40] if S[i, g] > 0.5 and not bad[g]})
S, genes = S[:, mk], genes[mk]
print(f"{len(T)} types, {len(mk)} gènes marqueurs", flush=True)

def run(sid):
    try: return _run(sid)
    except Exception as ex: print("ERREUR", sid, type(ex).__name__, ex, flush=True)

def _run(sid):
    a = ad.read_h5ad(f"{ROOT}/harmonized/{sid}.h5ad")
    if a.n_obs == 0: print("vide", sid, flush=True); return None
    a.var_names = a.var_names.astype(str)
    g = [x for x in genes if x in a.var_names]
    if len(g) < 200: return None
    gi = [list(genes).index(x) for x in g]; Sg = S[:, gi].T  # gènes x types
    Y = sp.csr_matrix(a.X, dtype=np.float32); tot = np.maximum(np.asarray(Y.sum(1)).ravel(), 1)
    Y = (sp.diags(1e4 / tot) @ Y[:, [a.var_names.get_loc(x) for x in g]]).toarray()
    W = np.array([nnls(Sg, y)[0] for y in Y]); W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    df = pd.DataFrame(W, columns=T); df.insert(0, "spot_id", a.obs_names.astype(str)); df.insert(1, "sample_id", sid)
    xy = a.obsm.get("spatial"); df.insert(2, "x", xy[:, 0] if xy is not None else np.nan); df.insert(3, "y", xy[:, 1] if xy is not None else np.nan)
    df.insert(4, "spatial_unit", a.uns.get("spatial_unit", "none")); df.insert(5, "total_counts", tot); df.insert(6, "n_marker_genes", len(g))
    return df

meta = pd.read_csv(f"{ROOT}/annotated/samples_meta.tsv", sep="\t")
todo = meta[meta.include & (meta.platform == "Visium")]["sample"].tolist()
with mp.get_context("fork").Pool(12) as p: out = [d for d in p.imap_unordered(run, todo) if d is not None]
spots = pd.concat(out, ignore_index=True)
spots.to_parquet(f"{ROOT}/annotated/spots.parquet", index=False)
print(f"FIN {len(spots)} spots, {spots.sample_id.nunique()}/{len(todo)} échantillons")
