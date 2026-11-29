"""Carreaux de tissu réel (512 × 512 µm, 1 µm par pixel) découpés dans les coupes Xenium/CosMx, pour peupler les coupes du poumon.
Pixel (uint8) : bits 0-4 = type HLCA + 1 (0 = fond), bit 5 = bord de cellule, bit 6 = noyau.
Contours réels (viewer/data/poly/<i>.bin) quand ils existent, sinon segmentation approchée par expansion de 6 µm autour du centre.
Chaque carreau reçoit un « bassin » anatomique : alv (alvéolaire, par lobe si connu), airway, vessel, pleura, tumor.
Écrit viewer/data/atlas_<groupe>.bin (16 carreaux par ligne) et viewer/data/patches.json. Usage : build_patches.py <pilot_dir>"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = sys.argv[1]; D = f"{ROOT}/viewer/data"
P, PER_ROW, MAXP = 512, 16, 512
S = json.load(open(f"{D}/sections.json")); types = S["types"]; NT = len(types); T = {t: i for i, t in enumerate(types)}
AIR = [T[t] for t in ("Basal", "Multiciliated lineage", "Secretory", "Submucosal Secretory") if t in T]
VES = [T[t] for t in ("EC arterial", "EC venous", "SM activated stress response", "Smooth muscle FAM83D+") if t in T]
rng = np.random.default_rng(7)

def load_poly(i):
    b = open(f"{D}/poly/{i}.bin", "rb").read(); nC, nVc, nN, nVn = np.frombuffer(b, np.uint32, 4); o = 16
    offC = np.frombuffer(b, np.uint32, nC + 1, o); o += 4 * (nC + 1)
    xyC = np.frombuffer(b, np.float32, 2 * nVc, o).reshape(-1, 2); o += 8 * nVc
    tC = np.frombuffer(b, np.uint8, nC, o); o += nC + (4 - nC % 4) % 4
    offN = np.frombuffer(b, np.uint32, nN + 1, o); o += 4 * (nN + 1)
    xyN = np.frombuffer(b, np.float32, 2 * nVn, o).reshape(-1, 2)
    return offC, xyC, tC, offN, xyN

def centroids(off, xy):
    n = np.diff(off).astype(np.float64); n[n == 0] = 1
    return np.add.reduceat(xy, off[:-1].astype(np.int64), axis=0)[: len(off) - 1] / n[:, None] if len(xy) else np.zeros((0, 2))

def render_poly(x0, y0, pc):
    offC, xyC, tC, offN, xyN, cC, cN = pc
    im = Image.new("L", (P, P)); d = ImageDraw.Draw(im); nu = Image.new("L", (P, P)); dn = ImageDraw.Draw(nu)
    for c in np.flatnonzero((cC[:, 0] > x0 - 40) & (cC[:, 0] < x0 + P + 40) & (cC[:, 1] > y0 - 40) & (cC[:, 1] < y0 + P + 40)):
        pts = [tuple(v) for v in (xyC[offC[c]:offC[c + 1]] - (x0, y0))]
        if len(pts) > 2: d.polygon(pts, fill=int(tC[c]) + 1, outline=(int(tC[c]) + 1) | 32)
    for c in np.flatnonzero((cN[:, 0] > x0 - 20) & (cN[:, 0] < x0 + P + 20) & (cN[:, 1] > y0 - 20) & (cN[:, 1] < y0 + P + 20)):
        pts = [tuple(v) for v in (xyN[offN[c]:offN[c + 1]] - (x0, y0))]
        if len(pts) > 2: dn.polygon(pts, fill=64)
    a = np.asarray(im).copy(); a[(np.asarray(nu) > 0) & (a > 0)] |= 64
    return a

def render_expansion(x0, y0, xy, t):
    m = 12; k = np.flatnonzero((xy[:, 0] > x0 - m) & (xy[:, 0] < x0 + P + m) & (xy[:, 1] > y0 - m) & (xy[:, 1] < y0 + P + m))
    seed = np.zeros((P + 2 * m, P + 2 * m), np.int32)
    ij = np.clip(np.floor(xy[k] - (x0 - m, y0 - m)).astype(int), 0, P + 2 * m - 1); seed[ij[:, 1], ij[:, 0]] = np.arange(1, len(k) + 1)
    dist, (iy, ix) = ndi.distance_transform_edt(seed == 0, return_indices=True)
    lab = seed[iy, ix]; lab[dist > 6] = 0
    a = np.where(lab > 0, t[k][np.maximum(lab - 1, 0)] + 1, 0).astype(np.uint8)
    edge = (lab > 0) & ((lab != np.roll(lab, 1, 0)) | (lab != np.roll(lab, 1, 1)) | (dist > 5))
    a[edge] |= 32; a[(dist <= 2.5) & (lab > 0)] |= 64
    return a[m:m + P, m:m + P]

def pool_of(s, comp):
    if s["group"] == "mesothelioma": return "pleura"
    if s["group"] in ("luad", "nsclc"): return "tumor"
    if s["region"] == "airway" and s["platform"] == "Xenium" and s["study"] == "MED:40399607": return "airway"  # biopsies endobronchiques
    if comp[AIR].sum() >= 0.3 or s.get("histo") == "bronchial" and comp[AIR].sum() >= 0.15: return "airway"
    if s.get("histo") == "vascular" or comp[VES].sum() >= 0.25: return "vessel"
    return "alv"

out = {}
for g in sorted({s["group"] for s in S["sections"]}):
    secs = [s for s in S["sections"] if s["group"] == g]; quota = max(2, MAXP // len(secs)); tiles, meta = [], []
    for s in secs:
        b = open(f"{D}/sec/{s['i']}.bin", "rb").read(); n = s["n"]
        xy = np.c_[np.frombuffer(b, np.float32, n, 0), np.frombuffer(b, np.float32, n, 4 * n)]; t = np.frombuffer(b, np.uint8, n, 8 * n)
        lo = xy.min(0); gx = np.floor((xy - lo) / P).astype(int)  # grille de carreaux
        sub = np.floor((xy - lo) / 16).astype(int)                 # couverture : cases de 16 µm occupées
        occ = np.zeros(sub.max(0)[::-1] + 1, bool); occ[sub[:, 1], sub[:, 0]] = True  # cases de 16 µm occupées
        tis = ndi.binary_fill_holes(ndi.binary_closing(np.pad(occ, 4), iterations=4))[4:-4, 4:-4]  # empreinte du tissu, alvéoles comprises
        B = P // 16; H, W = -(-tis.shape[0] // B), -(-tis.shape[1] // B)
        tis = np.pad(tis, ((0, H * B - tis.shape[0]), (0, W * B - tis.shape[1])))  # bord partiel admis (champs CosMx)
        frac = tis[:H * B, :W * B].reshape(H, B, W, B).mean((1, 3)) if H and W else np.zeros((0, 0))
        cand = [(cx, cy) for cy, cx in np.argwhere(frac >= (0.9 if s["platform"] == "Xenium" else 0.5))]  # champs CosMx < 512 µm
        if not cand: continue
        pick = [cand[j] for j in rng.permutation(len(cand))[:quota]]
        pc = None
        if s.get("poly"):
            offC, xyC, tC, offN, xyN = load_poly(s["i"]); pc = (offC, xyC, tC, offN, xyN, centroids(offC, xyC), centroids(offN, xyN))
        for (cx, cy) in pick:
            x0, y0 = lo[0] + cx * P, lo[1] + cy * P
            inside = (gx[:, 0] == cx) & (gx[:, 1] == cy)
            if inside.sum() < 30: continue  # carreau quasi vide (grande lumière, bord)
            bx = (xy[inside] - (x0, y0)) // (P // 8)  # chaque bande de bord (1/8) doit contenir des cellules : pas de carreau tronqué
            if s["platform"] == "Xenium" and min((bx[:, 0] == 0).sum(), (bx[:, 0] == 7).sum(), (bx[:, 1] == 0).sum(), (bx[:, 1] == 7).sum()) < 4: continue
            comp = np.bincount(t[inside], minlength=NT)[:NT].astype(float)
            comp[T["unassigned"]] = 0; comp = comp / max(comp.sum(), 1)
            tiles.append(render_poly(x0, y0, pc) if pc else render_expansion(x0, y0, xy, t))
            lobe = s["region"][5:] if s["region"].startswith("lobe:") else None
            meta.append(dict(s=s["i"], x=float(x0 + P / 2), y=float(y0 + P / 2), pool=pool_of(s, comp), lobe=lobe,
                             real=bool(pc), comp=[round(float(v), 3) for v in comp]))
    if len(tiles) > MAXP:
        keep = np.sort(rng.choice(len(tiles), MAXP, replace=False)); tiles = [tiles[k] for k in keep]; meta = [meta[k] for k in keep]
    rows = -(-len(tiles) // PER_ROW); atlas = np.zeros((rows * P, PER_ROW * P), np.uint8)
    for k, a in enumerate(tiles): atlas[(k // PER_ROW) * P:(k // PER_ROW + 1) * P, (k % PER_ROW) * P:(k % PER_ROW + 1) * P] = a
    atlas.tofile(f"{D}/atlas_{g}.bin"); out[g] = dict(rows=rows, patches=meta)
    pools = {}; [pools.__setitem__(m["pool"], pools.get(m["pool"], 0) + 1) for m in meta]
    print(g, len(tiles), "carreaux", pools, "contours réels", sum(m["real"] for m in meta), flush=True)
json.dump(dict(P=P, perRow=PER_ROW, groups=out), open(f"{D}/patches.json", "w"))
print("FIN")

