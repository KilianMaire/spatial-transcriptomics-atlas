"""Contours réels de segmentation (cellules + noyaux) pour la vue 2D, mêmes coordonnées que viewer/data/sec/<i>.bin.
Écrit viewer/data/poly/<i>.bin :
  uint32 nC, uint32 nVc, uint32 nN, uint32 nVn
  uint32 offC[nC+1], float32 xyC[2*nVc], uint8 typeC[nC]   (polygones de cellules, type HLCA)
  uint32 offN[nN+1], float32 xyN[2*nVn]                     (polygones de noyaux)
Met à jour viewer/data/sections.json (champ poly=true). Usage : build_polygons.py <pilot_dir>"""
import glob, gzip, io, json, os, re, sys
import numpy as np, pandas as pd

ROOT = sys.argv[1]; OUT = f"{ROOT}/viewer/data/poly"; os.makedirs(OUT, exist_ok=True)
S = json.load(open(f"{ROOT}/viewer/data/sections.json")); tix = {t: i for i, t in enumerate(S["types"])}
COSMX_UM_PER_PX = 0.12028  # même facteur que harmonize.py

def read(p):
    if ".parquet" in p: return pd.read_parquet(io.BytesIO(gzip.open(p).read()) if p.endswith(".gz") else p)
    return pd.read_csv(p)

def polys(df, idcol, xcol, ycol):
    df = df[[idcol, xcol, ycol]].copy()
    ids = df[idcol]
    if ids.dtype == object and len(ids) and isinstance(ids.iloc[0], bytes): ids = ids.str.decode("utf-8")
    df[idcol] = ids.astype(str)
    starts = np.flatnonzero(np.r_[True, df[idcol].values[1:] != df[idcol].values[:-1]])
    return df[idcol].values[starts], np.r_[starts, len(df)].astype(np.uint32), df[[xcol, ycol]].to_numpy(np.float32)

cells = pd.read_parquet(f"{ROOT}/annotated/cells.parquet", columns=["sample_id", "cell_id", "hlca_level3"])
done = 0
for s in S["sections"]:
    gsm = re.search(r"GSM\d+", s["id"])
    if not gsm: continue
    d = f"{ROOT}/raw_boundaries/{s['study'].replace(':', '_')}"
    fc = sorted(glob.glob(f"{d}/{gsm.group(0)}_*cell_boundaries*")) or sorted(glob.glob(f"{d}/{gsm.group(0)}_*polygons*"))
    fn = sorted(glob.glob(f"{d}/{gsm.group(0)}_*nucleus_boundaries*"))
    if not fc: continue
    try:
        c = read(fc[0])
        if "vertex_x" in c: idc, xc, yc, k = "cell_id", "vertex_x", "vertex_y", 1.0
        else:  # CosMx polygons.csv
            c["cell_id"] = c["fov"].astype(str) + "_" + c[[x for x in c.columns if x.lower() in ("cellid", "cell_id")][0]].astype(str)
            idc, xc, yc, k = "cell_id", "x_global_px", "y_global_px", COSMX_UM_PER_PX
        ids, off, xy = polys(c, idc, xc, yc); xy = xy * k - np.array(s["mid"], np.float32)
        lab = cells[cells.sample_id == s["id"]].set_index("cell_id").hlca_level3
        t = np.array([tix.get(x, tix["unassigned"]) for x in pd.Series(ids).map(lab).fillna("unassigned")], np.uint8)
        matched = float(pd.Series(ids).isin(lab.index).mean())
        if matched < 0.5:
            print("identifiants non appariés", s["id"], f"{matched:.0%}", flush=True); continue
        if fn:
            n = read(fn[0]); _, offn, xyn = polys(n, "cell_id", "vertex_x", "vertex_y"); xyn = xyn - np.array(s["mid"], np.float32)
        else: offn, xyn = np.zeros(1, np.uint32), np.zeros((0, 2), np.float32)
        with open(f"{OUT}/{s['i']}.bin", "wb") as f:
            f.write(np.array([len(off) - 1, len(xy), len(offn) - 1, len(xyn)], np.uint32).tobytes())
            f.write(off.tobytes()); f.write(xy.tobytes()); f.write(t.tobytes())
            f.write(b"\0" * ((4 - (len(t) % 4)) % 4))  # alignement 4 octets
            f.write(offn.astype(np.uint32).tobytes()); f.write(xyn.astype(np.float32).tobytes())
        s["poly"] = True; done += 1
        print("ok", s["i"], s["id"], len(off) - 1, "cellules", len(offn) - 1, "noyaux", f"appariées {matched:.0%}", flush=True)
    except Exception as ex:
        print("ERREUR", s["id"], type(ex).__name__, str(ex)[:200], flush=True)
json.dump(S, open(f"{ROOT}/viewer/data/sections.json", "w"))
print("FIN", done, "coupes avec contours")
