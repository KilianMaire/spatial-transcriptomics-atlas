"""Un AnnData normalisé par échantillon : X = comptes bruts (csr), obsm['spatial'] en µm si l'échelle est connue,
obs = clé d'étude, échantillon, plateforme, unité (spot/cellule), métadonnées GSM. Écrit harmonized/<échantillon>.h5ad
et harmonized/samples.tsv (QC). Usage : harmonize.py <pilot_dir>"""
import csv, glob, gzip, io, json, os, re, sys, traceback
import anndata as ad, numpy as np, pandas as pd, scanpy as sc, scipy.sparse as sp

ROOT = sys.argv[1]; OUT = f"{ROOT}/harmonized"; os.makedirs(OUT, exist_ok=True)
inv = json.load(open(f"{ROOT}/inventory/inventory.json"))
plat = {e["key"]: e["platform"] for e in inv}
gsm_meta = {s["gsm"]: s for e in inv for r in e["repos"] for s in r["samples"]}
SUF = re.compile(r"(filtered_feature_bc_matrix\.h5|cell_feature_matrix\.h5|matrix\.mtx|barcodes\.tsv|features\.tsv|genes\.tsv"
                 r"|tissue_positions(_list)?\.(csv|parquet)|scalefactors_json\.json|tissue_lowres_image\.png|cells\.(csv|parquet)"
                 r"|exprmat_file\.csv|metadata_file\.csv|fov_positions_file\.csv|\.h5ad|\.h5)(\.gz)?$", re.I)

def rd(path):  # lecture tolérante gzip
    return gzip.open(path, "rt") if path.endswith(".gz") else open(path)

def read_mtx(files):
    X = sc.read_mtx(files["matrix.mtx"]).X.T.tocsr()
    bc = pd.read_csv(files["barcodes.tsv"], sep="\t", header=None)[0].astype(str).values
    ft = pd.read_csv(files.get("features.tsv") or files["genes.tsv"], sep="\t", header=None)
    if X.shape[0] != len(bc): X = X.T.tocsr()
    a = ad.AnnData(X=X, obs=pd.DataFrame(index=bc), var=pd.DataFrame(index=ft[1 if ft.shape[1] > 1 else 0].astype(str).values))
    if ft.shape[1] > 1: a.var["gene_ids"] = ft[0].astype(str).values
    if ft.shape[1] > 2: a = a[:, ft[2].astype(str).str.contains("Gene", case=False).values].copy()
    return a

def visium_coords(a, files):
    p = files.get("tissue_positions.csv") or files.get("tissue_positions_list.csv") or files.get("tissue_positions.parquet")
    if not p: return
    if p.endswith((".parquet", ".parquet.gz")): pos = pd.read_parquet(p)
    else:
        pos = pd.read_csv(p, header=None)
        if not str(pos.iloc[0, 1]).lstrip("-").isdigit(): pos = pd.read_csv(p)
    pos = pos.set_index(pos.columns[0]); pos.columns = ["in_tissue", "array_row", "array_col", "pxl_row", "pxl_col"][:pos.shape[1]]
    a._inplace_subset_obs(a.obs_names.isin(pos.index))
    pos = pos.loc[a.obs_names]
    xy = pos[["pxl_col", "pxl_row"]].to_numpy(float)
    sf = files.get("scalefactors_json.json")
    if sf:
        s = json.load(rd(sf))
        um_per_px = 55.0 / s["spot_diameter_fullres"] if s.get("spot_diameter_fullres") else None
        if um_per_px: a.obsm["spatial"] = xy * um_per_px; a.uns["spatial_unit"] = "um"; return
    a.obsm["spatial"] = xy; a.uns["spatial_unit"] = "px"

def xenium_coords(a, files):
    p = files.get("cells.parquet") or files.get("cells.csv")
    c = pd.read_parquet(io.BytesIO(gzip.open(p).read()) if p.endswith(".gz") else p) if ".parquet" in p else pd.read_csv(p)
    c = c.set_index(c.columns[0]); c.index = c.index.astype(str)
    if isinstance(c.index[0], bytes): c.index = [i.decode() for i in c.index]
    keep = a.obs_names.isin(c.index); a._inplace_subset_obs(keep)
    a.obsm["spatial"] = c.loc[a.obs_names, ["x_centroid", "y_centroid"]].to_numpy(float); a.uns["spatial_unit"] = "um"

def cosmx(files):
    e = pd.read_csv(files["exprmat_file.csv"]); m = pd.read_csv(files["metadata_file.csv"])
    idx = lambda d: d["fov"].astype(str) + "_" + d["cell_ID"].astype(str)
    e.index = idx(e); m.index = idx(m)
    e = e[e["cell_ID"] != 0].drop(columns=["fov", "cell_ID"]).select_dtypes("number")
    e = e.loc[:, ~e.columns.str.contains(r"^(NegPrb|Negative|SystemControl|FalseCode)", case=False)]
    a = ad.AnnData(X=sp.csr_matrix(e.to_numpy(np.float32)), obs=pd.DataFrame(index=e.index), var=pd.DataFrame(index=e.columns))
    m = m.reindex(a.obs_names)
    for cx, cy, scale in (("CenterX_global_px", "CenterY_global_px", 0.12028), ("CenterX_local_px", "CenterY_local_px", 0.12028)):
        if cx in m:  # CosMx : 0,12028 µm/pixel (caméra 6K) ; à vérifier par étude
            a.obsm["spatial"] = m[[cx, cy]].to_numpy(float) * scale; a.uns["spatial_unit"] = "um"; break
    return a

def h5ad(path):
    import h5py
    with h5py.File(path) as f: tenx = "matrix" in f and "X" not in f
    if tenx: return sc.read_10x_h5(path)
    a = ad.read_h5ad(path)
    for layer in ("counts", "raw_counts"):
        if layer in a.layers: a.X = a.layers[layer]; break
    else:
        if a.raw is not None and a.raw.shape[0] == a.n_obs: a = ad.AnnData(X=a.raw.X, obs=a.obs, var=a.raw.var, obsm=a.obsm)
    a.layers.clear() if hasattr(a.layers, "clear") else None
    if "spatial" not in a.obsm:
        for k in ("X_spatial", "spatial_coords"):
            if k in a.obsm: a.obsm["spatial"] = np.asarray(a.obsm[k]); break
        else:
            cols = [c for c in (("x", "y"), ("x_centroid", "y_centroid"), ("X", "Y"), ("CenterX_global_px", "CenterY_global_px")) if set(c) <= set(a.obs)]
            if cols: a.obsm["spatial"] = a.obs[list(cols[0])].to_numpy(float)
    a.uns["spatial_unit"] = "unknown"
    return a

def is_counts(X):
    v = (X[:2000] if X.shape[0] > 2000 else X)
    v = v.data if sp.issparse(v) else np.asarray(v).ravel()
    return bool(len(v) and np.all(v >= 0) and np.allclose(v, np.round(v)))

rows = []
SKIP = set(sys.argv[2:])
for d in sorted(glob.glob(f"{ROOT}/raw/*")):
    if os.path.basename(d) in SKIP: continue
    key = os.path.basename(d).replace("_", ":", 1)
    groups = {}
    for f in glob.glob(f"{d}/*"):
        m = SUF.search(os.path.basename(f))
        if not m: continue
        prefix = os.path.basename(f)[: m.start()]
        suf = re.sub(r"\.gz$", "", m.group(1)).lower()
        if suf in (".h5ad", ".h5"): prefix, suf = os.path.basename(f), suf
        g = re.match(r"GSM\d+", prefix)
        if g and suf not in (".h5ad", ".h5"): prefix = g.group(0) + "_"
        groups.setdefault(prefix, {})[suf] = f
    for prefix, files in groups.items():
        sid = re.sub(r"[^A-Za-z0-9]+", "_", f"{key}_{prefix}").strip("_")
        row = {"sample": sid, "key": key, "platform": plat.get(key), "files": "|".join(sorted(files))}
        try:
            if "exprmat_file.csv" in files: a = cosmx(files)
            elif "cell_feature_matrix.h5" in files or "filtered_feature_bc_matrix.h5" in files or ".h5" in files:
                a = sc.read_10x_h5(files.get("cell_feature_matrix.h5") or files.get("filtered_feature_bc_matrix.h5") or files[".h5"])
            elif "matrix.mtx" in files: a = read_mtx(files)
            elif ".h5ad" in files: a = h5ad(files[".h5ad"])
            else: continue  # fichiers d'accompagnement seuls (images, positions sans matrice)
            a.var_names_make_unique()
            if "cells.parquet" in files or "cells.csv" in files: xenium_coords(a, files)
            elif any(k.startswith("tissue_positions") for k in files): visium_coords(a, files)
            a.X = sp.csr_matrix(a.X)
            gsm = re.match(r"(GSM\d+)", prefix)
            meta = gsm_meta.get(gsm.group(1), {}) if gsm else {}
            a.obs = a.obs.assign(study_key=key, sample_id=sid, platform=plat.get(key), gsm=gsm.group(1) if gsm else "",
                                 sample_title=meta.get("title", ""), sample_chars="; ".join(meta.get("chars", [])))
            row.update(n_obs=a.n_obs, n_vars=a.n_vars, counts=is_counts(a.X), spatial=a.uns.get("spatial_unit", "none") if "spatial" in a.obsm else "none",
                       median_counts=float(np.median(np.asarray(a.X.sum(1)).ravel())) if a.n_obs else 0, ensembl="gene_ids" in a.var)
            a.write_h5ad(f"{OUT}/{sid}.h5ad", compression="gzip")
            row["status"] = "ok"
        except Exception as ex:
            row.update(status="error", error=f"{type(ex).__name__}: {ex}"[:300])
        rows.append(row); print(row["status"], sid, row.get("n_obs"), row.get("spatial"), row.get("error", ""), flush=True)
pd.DataFrame(rows).to_csv(f"{OUT}/samples.tsv", sep="\t", index=False)
