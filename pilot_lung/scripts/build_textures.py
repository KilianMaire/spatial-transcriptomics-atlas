"""Textures de tissu continues par région (image quilting, Efros & Freeman 2001) à partir des carreaux réels de build_patches.py.
Les carreaux (512 µm, 1 µm/px) se recouvrent de 96 µm ; le raccord suit le chemin de coût minimal, coût = tissu présent,
donc les coutures passent par l'air des alvéoles plutôt qu'à travers les cellules.
Écrit viewer/data/tex_<groupe>.bin (couches T × T uint8, même codage que l'atlas) et viewer/data/textures.json.
Usage : build_textures.py <pilot_dir>"""
import json, sys
import numpy as np

ROOT = sys.argv[1]; D = f"{ROOT}/viewer/data"
PT = json.load(open(f"{D}/patches.json")); P, PER = PT["P"], PT["perRow"]
T, O = 6144, 96; STEP = P - O; N = -(-T // STEP)  # toile ≥ T + O, pour raccorder les bords (texture périodique)
rng = np.random.default_rng(11)

def orient(a, r):
    a = np.rot90(a, r % 4); return a[:, ::-1] if r >= 4 else a

def seam(cost, axis):
    """Chemin de coût minimal à travers la bande de recouvrement ; renvoie un masque True = garder l'existant."""
    c = cost if axis == 0 else cost.T  # parcours de haut en bas, la bande est en colonnes
    h, w = c.shape; acc = c.astype(np.float64).copy(); back = np.zeros((h, w), np.int8)
    for y in range(1, h):
        prev = np.stack([np.r_[np.inf, acc[y - 1, :-1]], acc[y - 1], np.r_[acc[y - 1, 1:], np.inf]])
        k = prev.argmin(0); back[y] = k - 1; acc[y] += prev[k, np.arange(w)]
    keep = np.zeros((h, w), bool); x = int(acc[-1].argmin())
    for y in range(h - 1, -1, -1):
        keep[y, :x] = True; x = max(0, min(w - 1, x + back[y, x]))
    return keep if axis == 0 else keep.T

out = {}
for g, G in PT["groups"].items():
    atlas = np.fromfile(f"{D}/atlas_{g}.bin", np.uint8).reshape(G["rows"] * P, PER * P)
    tile = lambda j: atlas[(j // PER) * P:(j // PER + 1) * P, (j % PER) * P:(j % PER + 1) * P]
    layers, meta = [], []
    for pool in ("alv", "airway", "vessel", "pleura", "tumor"):
        idx = [j for j, m in enumerate(G["patches"]) if m["pool"] == pool]
        if not idx: continue
        real = [j for j in idx if G["patches"][j]["real"]]
        if len(real) >= 30: idx = real  # contours réels seulement : la segmentation approchée (expansion 6 µm) comble les alvéoles
        cands = [(j, r) for j in idx for r in range(8)]
        small = np.stack([orient(((tile(j) & 31) > 0).reshape(P // 4, 4, P // 4, 4).mean((1, 3)), r) for j, r in cands])  # masques tissu ÷4
        fr = small.mean((1, 2)); target = float(np.median(fr)); sparse = fr < 0.6 * target  # densité de tissu typique du bassin
        if pool == "airway":  # paroi : moitié la plus dense (épithélium, sous-muqueuse), pas les alvéoles voisines des carottes bronchiques
            target = float(np.percentile(fr, 75)); sparse = fr < np.median(fr)
        canvas = np.zeros((N * STEP + O, N * STEP + O), np.uint8); blocks = np.zeros((N, N), np.int32); used = np.zeros(len(cands))
        o4 = O // 4
        for bi in range(N):
            for bj in range(N):
                y0, x0 = bi * STEP, bj * STEP
                cur = ((canvas[y0:y0 + P, x0:x0 + P] & 31) > 0).reshape(P // 4, 4, P // 4, 4).mean((1, 3))
                cost = np.zeros(len(cands))
                if bj: cost += ((small[:, :, :o4] - cur[None, :, :o4]) ** 2).sum((1, 2))
                if bi: cost += ((small[:, :o4, :] - cur[None, :o4, :]) ** 2).sum((1, 2))
                cost += used * 4.0 + (fr - target) ** 2 * (P // 4) ** 2 * 2.0 + sparse * 1e9  # répétition, dérive vers le vide
                ok = np.flatnonzero(cost <= cost.min() * 1.15 + 1.0); k = int(rng.choice(ok)); used[k] += 1
                j, r = cands[k]; new = orient(tile(j), r)
                keep = np.zeros((P, P), bool); old = canvas[y0:y0 + P, x0:x0 + P]
                t_old, t_new = (old & 31) > 0, (new & 31) > 0
                if bj: keep[:, :O] |= seam((t_old | t_new)[:, :O].astype(float) + 0.01, 0)
                if bi: keep[:O, :] |= seam((t_old | t_new)[:O, :].astype(float) + 0.01, 1)
                canvas[y0:y0 + P, x0:x0 + P] = np.where(keep, old, new); blocks[bi, bj] = j
        # périodicité : la colonne 0 doit prolonger la colonne T-1 ; raccord par coupe minimale entre canvas[:, T:T+O] et canvas[:, :O]
        a, b = canvas[:, T:T + O], canvas[:, :O]
        canvas[:, :O] = np.where(seam((((a & 31) > 0) | ((b & 31) > 0)).astype(float) + 0.01, 0), a, b)
        a, b = canvas[T:T + O, :], canvas[:O, :]
        canvas[:O, :] = np.where(seam((((a & 31) > 0) | ((b & 31) > 0)).astype(float) + 0.01, 1), a, b)
        tex = canvas[:T, :T]; layers.append(tex)
        area = np.bincount((tex[::2, ::2] & 31).ravel(), minlength=32)[:32] / tex[::2, ::2].size
        meta.append(dict(pool=pool, area=[round(float(a), 4) for a in area], blocks=blocks.tolist()))
        print(g, pool, len(idx), "carreaux →", f"{T} px, tissu {1 - area[0]:.0%} (carreaux : {target:.0%})", flush=True)
    np.stack(layers).tofile(f"{D}/tex_{g}.bin"); out[g] = dict(layers=meta)
json.dump(dict(T=T, step=STEP, O=O, groups=out), open(f"{D}/textures.json", "w"))
print("FIN")
