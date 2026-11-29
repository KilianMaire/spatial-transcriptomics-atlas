"""Bandes de paroi bronchique orientées, extraites des vraies coupes.
Dans chaque coupe qui a fourni des carreaux « paroi bronchique », on suit les bords tissu/air (pas de 1 µm) et on garde
ceux que borde un épithélium bronchique (Basal, Multiciliated, Secretory, Submucosal Secretory, avec des ciliées ou basales).
Le tissu y est « déplié » perpendiculairement au bord : ligne 0 = surface de la lumière, ligne 255 = 255 µm dans la paroi.
Les morceaux sont raccordés bout à bout (coupe minimale, texture périodique en longueur).
Sous-muqueuse : tissu réel situé à 120-600 µm d'un de ces bords, assemblé en texture continue (image quilting) ;
c'est ce qu'on met derrière la bande orientée, avant le parenchyme.
Écrit viewer/data/walls_<groupe>.bin (256 lignes × L, uint8, même codage que l'atlas), deep_<groupe>.bin (TD × TD)
et viewer/data/walls.json.
Usage : build_walls.py <pilot_dir> [aperçu.png]"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage import measure, morphology

ROOT = sys.argv[1]; D = f"{ROOT}/viewer/data"; DEPTH, MARGIN, OV = 256, 900, 48
WB, WMAX, DP, DO, TD = 120, 600, 256, 48, 2048  # sous-muqueuse : 120-600 µm du bord, carreaux de 256 µm, texture de 2048 µm
S = json.load(open(f"{D}/sections.json")); T = {t: i for i, t in enumerate(S["types"])}; sec = {s["i"]: s for s in S["sections"]}
EPI = [T[t] + 1 for t in ("Basal", "Multiciliated lineage", "Secretory", "Submucosal Secretory") if t in T]
CIL = [T[t] + 1 for t in ("Basal", "Multiciliated lineage") if t in T]
PT = json.load(open(f"{D}/patches.json")); rng = np.random.default_rng(5)

def load_poly(i):
    b = open(f"{D}/poly/{i}.bin", "rb").read(); nC, nVc, nN, nVn = np.frombuffer(b, np.uint32, 4); o = 16
    offC = np.frombuffer(b, np.uint32, nC + 1, o); o += 4 * (nC + 1)
    xyC = np.frombuffer(b, np.float32, 2 * nVc, o).reshape(-1, 2); o += 8 * nVc
    tC = np.frombuffer(b, np.uint8, nC, o); o += nC + (4 - nC % 4) % 4
    offN = np.frombuffer(b, np.uint32, nN + 1, o); o += 4 * (nN + 1)
    return offC, xyC, tC, offN, np.frombuffer(b, np.float32, 2 * nVn, o).reshape(-1, 2)

def render(s, x0, y0, w, h):
    """Image d'étiquettes à 1 µm de la boîte [x0, x0+w) × [y0, y0+h), coordonnées centrées de la coupe."""
    if s.get("poly"):
        offC, xyC, tC, offN, xyN = load_poly(s["i"])
        im = Image.new("L", (w, h)); d = ImageDraw.Draw(im); nu = Image.new("L", (w, h)); dn = ImageDraw.Draw(nu)
        first = xyC[offC[:-1].astype(np.int64)]
        for c in np.flatnonzero((first[:, 0] > x0 - 30) & (first[:, 0] < x0 + w + 30) & (first[:, 1] > y0 - 30) & (first[:, 1] < y0 + h + 30)):
            pts = [tuple(v) for v in (xyC[offC[c]:offC[c + 1]] - (x0, y0))]
            if len(pts) > 2: d.polygon(pts, fill=int(tC[c]) + 1, outline=(int(tC[c]) + 1) | 32)
        if len(offN) > 1:
            fN = xyN[offN[:-1].astype(np.int64)]
            for c in np.flatnonzero((fN[:, 0] > x0 - 20) & (fN[:, 0] < x0 + w + 20) & (fN[:, 1] > y0 - 20) & (fN[:, 1] < y0 + h + 20)):
                pts = [tuple(v) for v in (xyN[offN[c]:offN[c + 1]] - (x0, y0))]
                if len(pts) > 2: dn.polygon(pts, fill=64)
        a = np.asarray(im).copy(); a[(np.asarray(nu) > 0) & (a > 0)] |= 64; return a
    b = open(f"{D}/sec/{s['i']}.bin", "rb").read(); n = s["n"]  # segmentation approchée : expansion de 6 µm
    xy = np.c_[np.frombuffer(b, np.float32, n, 0), np.frombuffer(b, np.float32, n, 4 * n)]; t = np.frombuffer(b, np.uint8, n, 8 * n)
    k = np.flatnonzero((xy[:, 0] > x0) & (xy[:, 0] < x0 + w) & (xy[:, 1] > y0) & (xy[:, 1] < y0 + h))
    seed = np.zeros((h, w), np.int32); ij = np.floor(xy[k] - (x0, y0)).astype(int); seed[ij[:, 1], ij[:, 0]] = np.arange(1, len(k) + 1)
    dist, (iy, ix) = ndi.distance_transform_edt(seed == 0, return_indices=True); lab = seed[iy, ix]; lab[dist > 6] = 0
    a = np.where(lab > 0, t[k][np.maximum(lab - 1, 0)] + 1, 0).astype(np.uint8)
    a[(lab > 0) & ((lab != np.roll(lab, 1, 0)) | (lab != np.roll(lab, 1, 1)) | (dist > 5))] |= 32; a[(dist <= 2.5) & (lab > 0)] |= 64
    return a

def strips(lab):
    """Bords tissu/air bordés d'épithélium, dépliés le long des normales (lissées sur 30 µm) jusqu'à DEPTH µm."""
    tissue = ndi.binary_closing(lab > 0, morphology.disk(5), iterations=1)
    def small(m, a):  # composantes de moins de a µm²
        l, n = ndi.label(m); sz = np.bincount(l.ravel()); return (sz < a)[l] & m
    tissue = tissue & ~small(tissue, 3000); tissue = tissue | small(~tissue, 3000)
    t = (lab & 31).astype(np.int16); epi = np.isin(t, EPI); cil = np.isin(t, CIL); out, lin = [], []
    for c in measure.find_contours(np.pad(tissue, 1, constant_values=True).astype(np.float32), 0.5):
        c = c - 1
        seg = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; L = int(seg[-1])
        if L < 300: continue
        s1 = np.arange(L); c = np.c_[np.interp(s1, seg, c[:, 0]), np.interp(s1, seg, c[:, 1])]
        tg = np.gradient(ndi.gaussian_filter1d(c, 30, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        nrm = np.c_[-tg[:, 1], tg[:, 0]]
        probe = np.round(c + 8 * nrm).astype(int); okp = (probe >= 0).all(1) & (probe[:, 0] < tissue.shape[0]) & (probe[:, 1] < tissue.shape[1])
        if okp.any() and tissue[probe[okp, 0], probe[okp, 1]].mean() < 0.5: nrm = -nrm  # la normale doit entrer dans le tissu
        d = np.arange(DEPTH)
        pts = np.round(c[:, None, :] + nrm[:, None, :] * d[None, :, None]).astype(int)
        inb = (pts[..., 0] >= 0) & (pts[..., 1] >= 0) & (pts[..., 0] < lab.shape[0]) & (pts[..., 1] < lab.shape[1])
        pr, pc = np.clip(pts[..., 0], 0, lab.shape[0] - 1), np.clip(pts[..., 1], 0, lab.shape[1] - 1)
        st = np.where(inb, lab[pr, pc], 0).T  # DEPTH × L
        e = np.where(inb[:, :30], epi[pr[:, :30], pc[:, :30]], False).sum(1); ci = np.where(inb[:, :30], cil[pr[:, :30], pc[:, :30]], False).sum(1)
        good = ndi.uniform_filter1d((e >= 12).astype(float), 60) > 0.6
        runs, n = ndi.label(good)
        for r in range(1, n + 1):
            idx = np.flatnonzero(runs == r)
            if len(idx) >= 250 and ci[idx].sum() >= 0.05 * e[idx].sum() and inb[idx].mean() > 0.9:
                out.append(st[:, idx[0]:idx[-1] + 1]); lin.append(c[idx])
    return out, lin

def deep_tiles(lab, lin):
    """Carreaux de DP µm dont le tissu est à WB-WMAX µm d'un bord épithélial ; le liseré (< WB µm) est effacé."""
    m = np.ones(lab.shape, bool); p = np.round(np.concatenate(lin)).astype(int)
    m[p[:, 0].clip(0, lab.shape[0] - 1), p[:, 1].clip(0, lab.shape[1] - 1)] = False; d = ndi.distance_transform_edt(m); out = []
    for y in range(0, lab.shape[0] - DP + 1, DP // 2):
        for x in range(0, lab.shape[1] - DP + 1, DP // 2):
            t = lab[y:y + DP, x:x + DP].copy(); dd = d[y:y + DP, x:x + DP]; tis = (t & 31) > 0
            if tis.mean() < 0.3 or ((dd[tis] >= WB) & (dd[tis] <= WMAX)).mean() < 0.8: continue
            t[dd < WB] = 0; out.append(t)
    return out

def orient(a, r):
    a = np.rot90(a, r % 4); return a[:, ::-1] if r >= 4 else a

def quilt(tiles):
    """Texture périodique TD × TD par image quilting (même principe que build_textures.py, carreaux de DP µm)."""
    cands = [orient(t, r) for t in tiles for r in range(8)]; st = DP - DO; N = -(-TD // st); o8 = DO // 8
    small = np.stack([((t & 31) > 0).reshape(DP // 8, 8, DP // 8, 8).mean((1, 3)) for t in cands]); fr = small.mean((1, 2))
    target = float(np.median(fr)); cv = np.zeros((N * st + DO, N * st + DO), np.uint8); used = np.zeros(len(cands))
    for bi in range(N):
        for bj in range(N):
            y0, x0 = bi * st, bj * st; old = cv[y0:y0 + DP, x0:x0 + DP]; cur = ((old & 31) > 0).reshape(DP // 8, 8, DP // 8, 8).mean((1, 3))
            cost = used * 4.0 + (fr - target) ** 2 * (DP // 8) ** 2 * 2.0
            if bj: cost += ((small[:, :, :o8] - cur[None, :, :o8]) ** 2).sum((1, 2))
            if bi: cost += ((small[:, :o8, :] - cur[None, :o8, :]) ** 2).sum((1, 2))
            k = int(rng.choice(np.flatnonzero(cost <= cost.min() * 1.15 + 1.0))); used[k] += 1; new = cands[k]
            tis = (((old & 31) > 0) | ((new & 31) > 0)).astype(float) + 0.01; keep = np.zeros((DP, DP), bool)
            if bj: keep[:, :DO] |= seam(tis[:, :DO])
            if bi: keep[:DO, :] |= seam(tis[:DO, :].T).T
            cv[y0:y0 + DP, x0:x0 + DP] = np.where(keep, old, new)
    a, b = cv[:, TD:TD + DO], cv[:, :DO]; cv[:, :DO] = np.where(seam((((a & 31) > 0) | ((b & 31) > 0)).astype(float) + 0.01), a, b)
    a, b = cv[TD:TD + DO, :], cv[:DO, :]; cv[:DO, :] = np.where(seam(((((a & 31) > 0) | ((b & 31) > 0)).astype(float) + 0.01).T).T, a, b)
    return cv[:TD, :TD]

def seam(cost):
    """Chemin vertical de coût minimal ; masque True = garder la gauche."""
    h, w = cost.shape; acc = cost.astype(np.float64).copy(); back = np.zeros((h, w), np.int8)
    for y in range(1, h):
        prev = np.stack([np.r_[np.inf, acc[y - 1, :-1]], acc[y - 1], np.r_[acc[y - 1, 1:], np.inf]])
        k = prev.argmin(0); back[y] = k - 1; acc[y] += prev[k, np.arange(w)]
    keep = np.zeros((h, w), bool); x = int(acc[-1].argmin())
    for y in range(h - 1, -1, -1): keep[y, :x] = True; x = max(0, min(w - 1, x + back[y, x]))
    return keep

def join(parts):
    out = parts[0]
    for p in parts[1:]:
        a, b = out[:, -OV:], p[:, :OV]; k = seam((((a & 31) > 0) | ((b & 31) > 0)).astype(float) + 0.01)
        out = np.concatenate([out[:, :-OV], np.where(k, a, b), p[:, OV:]], 1)
    a, b = out[:, -OV:], out[:, :OV]; k = seam((((a & 31) > 0) | ((b & 31) > 0)).astype(float) + 0.01)  # périodicité
    return np.concatenate([np.where(k, a, b), out[:, OV:-OV]], 1)

meta, prev = {}, []
for g, G in PT["groups"].items():
    src = {}
    for m in G["patches"]:
        if m["pool"] == "airway": src.setdefault(m["s"], []).append((m["x"], m["y"]))
    parts, deep = [], []
    for i, cs in src.items():
        s = sec[i]; done = []
        for (x, y) in cs:  # une boîte de ±MARGIN µm autour de chaque carreau bronchique (sans doublon)
            if any(abs(x - a) < MARGIN and abs(y - b) < MARGIN for a, b in done): continue
            done.append((x, y)); x0, y0 = int(x - MARGIN), int(y - MARGIN)
            lab = render(s, x0, y0, 2 * MARGIN, 2 * MARGIN); st, lin = strips(lab); parts += st
            if lin: deep += deep_tiles(lab, lin)
    if not parts: print(g, "aucune bande d'épithélium", flush=True); continue
    tot = sum(p.shape[1] for p in parts)
    order = list(rng.permutation(len(parts))); seq = [parts[k] for k in order]
    while sum(p.shape[1] for p in seq) < 4096: seq += [p[:, ::-1] for p in seq]  # trop court : on complète en miroir
    wall = join(seq)[:, :16384]
    wall.tofile(f"{D}/walls_{g}.bin"); meta[g] = dict(L=int(wall.shape[1]), n=len(parts), um=int(tot), deep=len(deep))
    if deep: quilt(deep).tofile(f"{D}/deep_{g}.bin")
    print(g, len(deep), "carreaux de sous-muqueuse", flush=True)
    print(g, len(parts), "bandes,", tot, "µm de bord épithélial →", wall.shape, flush=True)
    prev.append(wall[:, :1500])
json.dump(dict(depth=DEPTH, deepT=TD, groups=meta), open(f"{D}/walls.json", "w"))
if len(sys.argv) > 2 and prev:
    pal = np.array([[13, 17, 23]] + [[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)] for h in
          ["#4e79a7","#f28e2b","#e15759","#76b7b2","#59a14f","#edc948","#b07aa1","#ff9da7","#9c755f","#bab0ac","#1f77b4","#ff7f0e","#2ca02c","#d62728","#9467bd","#8c564b","#e377c2","#bcbd22","#17becf","#aec7e8","#ffbb78","#98df8a","#ff9896","#c5b0d5","#f7b6d2","#3a3f45"]] + [[0, 0, 0]] * 5, np.uint8)
    Image.fromarray(np.vstack([pal[p & 31] for p in prev])).save(sys.argv[2])
print("FIN")
