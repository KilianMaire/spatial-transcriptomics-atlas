"""Coupes frontales du poumon HRA (CC BY 4.0), de la face antérieure (z max) vers le dos, pour le visualiseur.
Chaque coupe est une grille de pixels de 256 µm (= un carreau de tissu réel). Octet par pixel :
  bits 0-2 : 0 hors poumon, 1-5 parenchyme du lobe (LUL, LLL, RUL, RML, RLL), 6 paroi bronchique, 7 lumière bronchique
  bit 3    : parenchyme à moins de 3 mm d'une paroi bronchique (axe broncho-vasculaire)
  bits 4-7 : distance 3D à la surface du poumon, en mm (plafonnée à 15)
Poumon droit seul : les coupes des autres groupes ne disent pas de quel côté elles viennent, le gauche serait un doublon.
Écrit viewer/data/slices/<k>.bin et viewer/data/slices.json. Usage : build_slices.py <pilot_dir>"""
import json, os, sys
import numpy as np, trimesh
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage import measure

ROOT = sys.argv[1]; OUT = f"{ROOT}/viewer/data/slices"; os.makedirs(OUT, exist_ok=True)
PX, STEP = 256e-6, 2e-3
LOBES = ["LUL", "LLL", "RUL", "RML", "RLL"]
KEYS = {
    "LUL": ["left_apical_bronchopulmonary", "left_anterior_bronchopulmonary", "left_posterior_bronchopulmonary", "left_lingula_superior_bronchopulmonary", "left_lingula_inferior_bronchopulmonary"],
    "LLL": ["left_superior_bronchopulmonary", "left_anterior_basal_bronchopulmonary", "left_lateral_basal_bronchopulmonary", "left_medial_basal_bronchopulmonary", "left_posetrior_basal_bronchopulmonary"],
    "RUL": ["right_apical_bronchopulmonary", "right_posterior_bronchopulmonary", "right_anterior_bronchopulmonary"],
    "RML": ["right_lateral_bronchopulmonary", "right_medial_bronchopulmonary"],
    "RLL": ["right_superior_bronchopulmonary", "right_anterior_basal_bronchopulmonary", "right_lateral_basal_bronchopulmonary", "right_medial_basal_bronchopulmonary", "right_posterior_basal_bronchopulmonary"],
}
meshes = {g.metadata["name"]: g for g in trimesh.load(f"{ROOT}/ref/hra/vh_m_lung.glb").dump(concatenate=False)}
seg = {n: m for n, m in meshes.items() if "bronchopulmonary_segment" in n and n.startswith("VH_M_right")}
lobe_of = {n: next(i + 1 for i, l in enumerate(LOBES) if any(k in n for k in KEYS[l])) for n in seg}
air = [m for n, m in meshes.items() if "bronch" in n and "segment" not in n or n.endswith("_basal")]
lo = np.min([m.bounds[0] for m in seg.values()], 0) - 2e-3; hi = np.max([m.bounds[1] for m in seg.values()], 0) + 2e-3

def raster(mesh, z, px, shape, width=1):
    """Contour de la section du maillage au plan z, tracé en pixels (grille d'origine lo, pas px)."""
    s = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])
    im = Image.new("L", shape[::-1]); d = ImageDraw.Draw(im)
    for a, b in s:  # y image vers le bas = y anatomique vers le haut, inversé
        d.line([((a[0] - lo[0]) / px, (hi[1] - a[1]) / px), ((b[0] - lo[0]) / px, (hi[1] - b[1]) / px)], fill=1, width=width)
    return np.asarray(im, bool)

def filled(lines): return ndi.binary_fill_holes(ndi.binary_closing(lines, iterations=1)) | lines

# 1) volume à 1 mm : les segments HRA sont des surfaces ouvertes ; chaque poumon (segments + hile) se ferme et se remplit
V = 1e-3; shape = tuple(np.ceil((hi - lo) / V).astype(int)[::-1])  # (z depuis l'avant, y depuis le haut, x)
def vox(ms, lab=None, out=None):
    out = np.zeros(shape, np.uint8) if out is None else out
    for m in ms:
        p, _ = trimesh.sample.sample_surface(m, int(m.area / (0.3e-3) ** 2) + 100, seed=0)
        ijk = np.floor(np.c_[(hi[2] - p[:, 2]), (hi[1] - p[:, 1]), (p[:, 0] - lo[0])] / V).astype(int)
        ijk = np.clip(ijk, 0, np.array(shape) - 1); out[ijk[:, 0], ijk[:, 1], ijk[:, 2]] = lab(m) if lab else 1
    return out
lung = np.zeros(shape, bool)
for side in ("right",):
    surf = vox([m for n, m in seg.items() if n.startswith("VH_M_" + side)] + [m for n, m in meshes.items() if "hilum" in n and n.endswith("_" + side[0].upper())])
    lung |= ndi.binary_fill_holes(ndi.binary_closing(surf > 0, iterations=1))
name_of = {id(m): n for n, m in seg.items()}
lab = vox(seg.values(), lambda m: lobe_of[name_of[id(m)]])
idx = ndi.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
lobe3 = np.where(lung, lab[idx[0], idx[1], idx[2]], 0).astype(np.uint8); del idx
dist = ndi.distance_transform_edt(lung).astype(np.float32)  # mm jusqu'à la surface
smooth = ndi.gaussian_filter(lung.astype(np.float32), 0.8)
# nodule tumoral (groupes cancer) : sphère de 15 mm dans le lobe supérieur droit, à ~20 mm de la plèvre
c = np.argwhere((lobe3 == 3) & (np.abs(dist - 20) < 1)); c = c[len(c) // 2]
nodule = dict(x=float(lo[0] + (c[2] + 0.5) * V), y=float(hi[1] - (c[1] + 0.5) * V), z=float(hi[2] - (c[0] + 0.5) * V), r=0.015)
print("volume poumon (L)", round(lung.sum() / 1e6, 2), [round((lobe3 == i).sum() / 1e6, 2) for i in range(1, 6)], flush=True)

# 2) coupes fines à 256 µm
zs = np.arange(hi[2], lo[2], -STEP); info = []
Hf, Wf = int(np.ceil((hi[1] - lo[1]) / PX)), int(np.ceil((hi[0] - lo[0]) / PX))
yy, xx = np.mgrid[0:Hf, 0:Wf]; cy, cx = (yy + 0.5) * PX / V - 0.5, (xx + 0.5) * PX / V - 0.5
ny, nx = np.clip(np.round(cy).astype(int), 0, shape[1] - 1), np.clip(np.round(cx).astype(int), 0, shape[2] - 1)
for k, z in enumerate(zs):
    ci = min(int((hi[2] - z) / V), shape[0] - 1)
    inl = ndi.map_coordinates(smooth[ci], [cy, cx], order=1) > 0.5
    lobe = np.where(inl, lobe3[ci][ny, nx], 0).astype(np.uint8)
    lobe[inl & (lobe == 0)] = ndi.maximum_filter(lobe, 5)[inl & (lobe == 0)]
    lines = np.zeros((Hf, Wf), bool); disk = np.zeros((Hf, Wf), bool)
    for m in air:
        l = raster(m, z, PX, (Hf, Wf)); lines |= l; disk |= filled(l)
    lines = ndi.binary_dilation(lines, iterations=1)
    inner = ndi.distance_transform_edt(disk)
    wall = (lines | (disk & (inner <= 1e-3 / PX))) & inl
    lumen = disk & ~wall & inl
    code = lobe.copy(); code[wall] = 6; code[lumen] = 7
    near = (ndi.distance_transform_edt(~wall) <= 3e-3 / PX) & (lobe > 0) & ~wall & ~lumen
    code[near] |= 8
    d = np.minimum(dist[ci][ny, nx], 15).astype(np.uint8)
    code[code > 0] |= (d[code > 0] << 4)
    code.tofile(f"{OUT}/{k}.bin")
    # lumières : distance signée au bord (µm, > 0 dans la paroi), identifiant de la lumière la plus proche et position le long du bord (16 bits), grille de 512 µm
    labl, nl = ndi.label(lumen); lums = []
    d_out, (iy, ix) = ndi.distance_transform_edt(~lumen, return_indices=True); d_in = ndi.distance_transform_edt(lumen)
    sd = (d_out - d_in) * PX * 1e6
    near = np.where(d_out * PX < 1.5e-3, labl[iy, ix], 0); near[lumen] = labl[lumen]
    # position le long du contour lissé (fraction de la circonférence) de son point le plus proche : la paroi s'enroule
    # à vitesse constante le long du bord, même pour une lumière allongée (bronche coupée en long)
    nr = near[::2, ::2]; u16 = np.zeros(nr.shape, np.uint16); gy, gx = np.mgrid[:nr.shape[0], :nr.shape[1]] * 2
    for c in range(1, min(nl, 254) + 1):
        m = labl == c; yy, xx = np.nonzero(m)
        ct = max(measure.find_contours(np.pad(m, 1).astype(np.float32), 0.5), key=len) - 1
        if len(ct) > 8: ct = ndi.gaussian_filter1d(ct, 1.5, axis=0, mode="wrap")  # escalier de 256 µm adouci
        seg = np.r_[0, np.cumsum(np.hypot(*np.diff(ct, axis=0).T))]; C = max(float(seg[-1]), 1.0)
        s1 = np.arange(0, C, 0.125); dense = np.c_[np.interp(s1, seg, ct[:, 0]), np.interp(s1, seg, ct[:, 1])]  # tous les 32 µm
        sel = nr == c
        if sel.any(): u16[sel] = np.round(s1[cKDTree(dense).query(np.c_[gy[sel], gx[sel]])[1]] / C * 65535).astype(np.uint16)
        lums.append([round(float(xx.mean() + 0.5), 2), round(float(yy.mean() + 0.5), 2), round(C * PX * 1e6, 1)])
    near[near > 254] = 0
    np.stack([np.clip(np.round(sd[::2, ::2] / 8), -127, 127).astype(np.int16) + 128, near[::2, ::2], u16 & 255, u16 >> 8], -1).astype(np.uint8).tofile(f"{OUT}/{k}_l.bin")
    n = int((code > 0).sum()); info.append(dict(k=k, z=float(z), n=n, lumens=lums))
    print(k, round(float(z), 4), "pixels poumon", n, "paroi", int(wall.sum()), "lumière", int(lumen.sum()), flush=True)
json.dump(dict(px=PX, step=STEP, x0=float(lo[0]), y1=float(hi[1]), W=int(code.shape[1]), H=int(code.shape[0]), W2=int(code[::2, ::2].shape[1]), H2=int(code[::2, ::2].shape[0]), lobes=LOBES, nodule=nodule, slices=info),
          open(f"{ROOT}/viewer/data/slices.json", "w"))
# aperçu de contrôle
k = int(np.argmax([s["n"] for s in info])); c = np.fromfile(f"{OUT}/{k}.bin", np.uint8).reshape(code.shape)
pal = np.array([[0, 0, 0], [78, 121, 167], [242, 142, 43], [89, 161, 79], [237, 201, 72], [176, 122, 161], [255, 255, 255], [90, 30, 30]], np.uint8)
img = pal[c & 7]; img[(c & 8) > 0] //= 2; img[((c >> 4) <= 1) & (c > 0)] = [255, 0, 255]
Image.fromarray(img).save(sys.argv[2] if len(sys.argv) > 2 else f"{ROOT}/viewer/data/slices_preview.png")
print("FIN", len(zs), "coupes ; aperçu coupe", k)
