"""Model-free check of deposit annotations against GEO supplementary file lists.

Random sample (fixed seed) of studies annotated 'raw' or 'processed' that cite a GEO series; file names of all
cited series are searched for platform-specific spatial signatures. No language model involved.
Usage: python3 -I geo_check.py atlas.json out.csv [n_raw] [n_processed]
"""
import csv, json, random, re, subprocess, sys, time

# unambiguous spatial signatures (coordinates, images, instrument outputs)
SPATIAL = re.compile(r"tissue_positions|scalefactors|tissue_(hi|low)res|spatial|visium|xenium|cell_boundaries|"
    r"transcripts?\.(parquet|csv|zarr)|detected_transcripts|cell_by_gene|cell_metadata|exprmat|fov_positions|tx_file|"
    r"polygons|\.dcc|\.pkc|geomx|\.gef|\.gem|cellbin|bead_?locations|puck|merfish|merscope|cosmx|coord|position|"
    r"\.ndpi|\.svs|\.tiff?|\.jpe?g|\.png|slide.?seq|stereo|dbit|seqfish|starmap", re.I)
MATRIX = re.compile(r"\.h5|\.h5ad|\.rds|\.rdata|matrix|\.mtx|counts?|expression|\.loom|\.zarr|\.qs", re.I)

def fetch(url):
    for wait in (0, 20, 60):
        time.sleep(wait)
        p = subprocess.run(["curl", "-s", "-f", "-L", "-m", "60", url], capture_output=True, text=True, errors="ignore")
        if p.returncode == 0: return p.stdout
        if p.returncode == 22: return None  # HTTP error (e.g. no filelist.txt)
    return None

def files(gse):
    base = f"https://ftp.ncbi.nlm.nih.gov/geo/series/{gse[:-3]}nnn/{gse}/suppl/"
    txt = fetch(base + "filelist.txt")
    if txt: return [l.split("\t")[1] for l in txt.splitlines()[1:] if l.count("\t") >= 2]
    html = fetch(base)
    return re.findall(r'href="([^"?/]+)"', html) if html else None

studies = json.load(open(sys.argv[1]))["studies"]
rng = random.Random(20261228)
n = {"raw": int(sys.argv[3]) if len(sys.argv) > 3 else 150, "processed": int(sys.argv[4]) if len(sys.argv) > 4 else 50}
out = []
for status, size in n.items():
    pool = []
    for s in sorted(studies, key=lambda s: s["id"]):
        if s["s"] != status: continue
        gses = sorted({m for l in s["l"] if l[3].startswith("spatial") for m in re.findall(r"GSE\d{4,}", f"{l[1]} {l[2]}")})
        if gses: pool.append((s, gses))
    print(status, "studies with a GEO series:", len(pool), file=sys.stderr)
    for s, gses in rng.sample(pool, size):
        names, missing = [], 0
        for g in gses[:6]:
            f = files(g); time.sleep(0.5)
            if f is None: missing += 1
            else: names += f
        data = [x for x in names if not x.lower().startswith("filelist")]
        verdict = ("spatial_files" if any(SPATIAL.search(x) for x in data) else
                   "matrix_only" if any(MATRIX.search(x) for x in data) else
                   "other_files" if data else
                   "unreachable" if missing else "no_supplementary_files")
        out.append([status, s["id"], s["mp"], " ".join(gses), len(data), verdict, "; ".join(data[:8])])
        print(len(out), s["id"], verdict, file=sys.stderr, flush=True)
w = csv.writer(open(sys.argv[2], "w"))
w.writerow(["annotated_status", "atlas_id", "main_platform", "series", "n_files", "verdict", "example_files"])
w.writerows(out)
