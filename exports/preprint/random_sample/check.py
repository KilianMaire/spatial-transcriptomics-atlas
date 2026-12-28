"""data/agents14_statut/check.py applied to the random sample of unread articles; same rules, only the input differs.
Usage (from the project root): /usr/bin/python3 -I exports/preprint/random_sample/check.py <cache dir>"""
import json, re, time, subprocess, collections, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path(__file__).resolve().parent
CACHE = Path(__import__("sys").argv[1])  # listing cache, outside the project
def status(r):  # as scripts/export_site.py
    if not r.get("spatial_used_for_real"): return "not_used"
    if r.get("spatial_data_origin") == "public_reuse": return "public_reuse"
    return {"yes": "raw", "processed_only": "processed", "controlled": "controlled", "on_request": "on_request",
            "no": "not_deposited"}.get(r.get("own_spatial_data_deposited"), "unclear")
meta = {r["key"]: r for f in sorted((D / "in").glob("batch_*.json")) for r in json.loads(f.read_text())}
S = []
for f in sorted((D / "out").glob("batch_*.jsonl")):
    for line in f.read_text().splitlines():
        if not line.strip(): continue
        r = json.loads(line); m = meta[r["key"]]; seen_ids, ls = set(), []
        for l in r.get("data_links") or []:
            ident = (l.get("accession") or l.get("url") or "").upper()
            c = str(l.get("content"))
            if (c.startswith("spatial") or c == "scrna") and ident and ident not in seen_ids:
                seen_ids.add(ident); ls.append([l.get("repo"), l.get("accession"), l.get("url"), c, l.get("verified")])
        S.append({"k": r["key"], "id": None, "t": m["title"], "doi": m["doi"], "pmc": m["pmcid"], "s": status(r), "l": ls,
                  "pl": r.get("platforms_used") or []})
S = [s for s in S if s["s"] not in ("public_reuse", "not_used")]
RAW = re.compile(r"fastq|\.bam\b|tissue_positions|scalefactors|\.tiff?\b|\.ndpi|\.svs|\.btf|_(hires|lowres)_image|spatial\.tar|transcripts\.(csv|parquet)|cell_boundaries|nucleus_boundaries|"
                 r"morphology|detected_transcripts|tx_file|fov_positions|\.dcc\b|\.gef\b|\.gem(\.gz)?\b|outs\.(zip|tar)|binned_outputs|square_0|cell_by_gene|polygons|experiment\.xenium|aligned_fiducials|\.czi|\.nd2", re.I)
PROC = re.compile(r"\.h5ad|\.rds|\.rdata|\.rda\b|h5seurat|seurat|\.h5\b|matrix\.mtx|features\.tsv|barcodes\.tsv|counts?[_.\-]|\.loom|\.zarr|expr|matrix", re.I)
last = collections.defaultdict(float)
locks = collections.defaultdict(threading.Lock)

def wait(host, gap):
    with locks[host]:
        time.sleep(max(0, gap - (time.time() - last[host]))); last[host] = time.time()

def get(url, host, gap):
    cache = CACHE / re.sub(r"[^A-Za-z0-9]+", "_", url)[-180:]
    if cache.exists():
        return cache.read_text()
    for i in range(3):
        wait(host, gap)
        # curl : urllib se bloque sur Europe PMC
        r = subprocess.run(["curl", "-s", "-L", "--max-time", "40", "--max-filesize", "4000000", "-A", "spatial-atlas-check", "-w", "\n%{http_code}", url], capture_output=True)
        body, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n")
        if code == "200": cache.write_text(body); return body
        if code in ("403", "404") or (code == "500" and host == "epmc"): cache.write_text(""); return ""
        print("échec", code, r.returncode, url[:110], flush=True)
        time.sleep(3 * (i + 1))
    return None

def files(acc, url):
    """Liste des noms de fichiers d'un dépôt ; None si illisible."""
    a, u = str(acc or ""), str(url or "")
    m = re.search(r"GSE\d+", a + " " + u)
    if m:
        g = m.group(0); stub = g[:-3] + "nnn"
        lst = get(f"https://ftp.ncbi.nlm.nih.gov/geo/series/{stub}/{g}/suppl/filelist.txt", "ftp", 0.4)
        meta = get(f"https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={g}&targ=self&form=text&view=brief", "geo", 0.5)
        if meta is None: return None
        names = re.findall(r"^!Series_supplementary_file = (\S+)", meta, re.M)
        names += [l.split("\t")[1] for l in (lst or "").splitlines()[1:] if "\t" in l]
        if "SuperSeries of" in meta:
            for sub in re.findall(r"SuperSeries of: (GSE\d+)", meta)[:8]:
                f = files(sub, "")
                if f is None: return None
                names += f
        return names
    m = re.search(r"zenodo\.(\d+)|zenodo\.org/records?/(\d+)", a + " " + u)
    if m:
        t = get(f"https://zenodo.org/api/records/{m.group(1) or m.group(2)}", "zen", 1.2)
        if not t: return None
        return [f["key"] for f in json.loads(t).get("files", [])] or None
    m = re.search(r"figshare\S*?(\d{6,})", a + " " + u)
    if m:
        t = get(f"https://api.figshare.com/v2/articles/{m.group(1)}", "fig", 1.0)
        if not t: return None
        return [f["name"] for f in json.loads(t).get("files", [])] or None
    return None

out = (D / "candidats.jsonl").open("w"); stat = collections.Counter()
def check(s):
    names, seen, unreadable, found = [], 0, 0, []
    links = [l for l in s["l"] if str(l[3]).startswith("spatial")]
    for l in links:
        f = files(l[1], l[2])
        if f is None: unreadable += 1
        else: seen += 1; names += f
    if not links and s["pmc"] and s["s"] in ("unclear", "on_request", "not_deposited"):
        x = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{s['pmc']}/fullTextXML", "epmc", 0.3) or ""
        sec = " ".join(re.findall(r'(?is)(?:data[ -](?:and code |and materials )?availability|availability of data)(.{0,2500})', re.sub(r"<[^>]+>", " ", x)))
        found = sorted(set(re.findall(r"GSE\d{5,}|zenodo\.\d{5,}|E-MTAB-\d+|HRA\d{6}", sec)))
    text = " ".join(names)
    seen_status = "raw" if RAW.search(text) else "processed" if PROC.search(text) else "none" if seen else "unreadable"
    a = s["s"]
    why = None
    if a == "raw" and seen_status in ("processed", "none"): why = "noté brut, pas de fichier brut reconnu"
    elif a == "processed" and seen_status == "raw": why = "noté traité, fichiers bruts vus"
    elif a in ("unclear", "not_deposited", "on_request", "controlled") and seen_status in ("raw", "processed"): why = "noté non public, fichiers publics vus"
    elif a in ("unclear", "not_deposited", "on_request") and found: why = "accession dans la section disponibilité, absente de la fiche"
    stat[(a, seen_status)] += 1
    row = None
    if why:
        row = {"key": s["k"], "id": s["id"], "title": s["t"], "doi": s["doi"], "pmcid": s["pmc"], "status": a, "why": why,
               "platforms": s["pl"], "links": [l[:4] for l in s["l"]], "found": found, "files_sample": names[:40], "unreadable_links": unreadable}
    return (a, seen_status), row

# les études avec liens d'abord ; la recherche de texte intégral, plus lente, ensuite
S.sort(key=lambda s: not any(str(l[3]).startswith("spatial") for l in s["l"]))
with ThreadPoolExecutor(8) as pool:
    for n, (k, row) in enumerate(pool.map(check, S), 1):
        stat[k] += 1
        if row: out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush()
        if n % 100 == 0: print(n, "/", len(S), flush=True)
print("fini", len(S)); [print(k, v) for k, v in sorted(stat.items())]
