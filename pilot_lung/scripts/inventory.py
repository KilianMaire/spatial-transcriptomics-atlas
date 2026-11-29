"""Inventaire des études poumon humain (hors GeoMx) : fichiers et tailles GEO/Zenodo, échantillons GSM."""
import json, re, sqlite3, sys, time, urllib.request
DB, OUT = sys.argv[1], sys.argv[2]
db = sqlite3.connect(DB)
studies = db.execute("""
 select distinct d.key, d.main_platform, d.own_spatial_data_deposited from atlas_studies_downloadable d
 join atlas_tissues t on t.key=d.key join atlas_species s on s.key=d.key
 where t.tissue in ('lung','airway') and s.species='human' and d.own_spatial_data_deposited in ('yes','processed_only')
   and d.main_platform != 'GeoMx'""").fetchall()
links = {}
for k, repo, acc, url in db.execute("select key, repo, accession, url from atlas_data_links where content like 'spatial%'"):
    links.setdefault(k, []).append((repo, acc, url))

def get(url):
    for a in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "spatial-atlas-inventory"}), timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            time.sleep(2 * (a + 1))

def geo_files(gse):
    stub = re.sub(r"\d{1,3}$", "nnn", gse)
    txt = get(f"https://ftp.ncbi.nlm.nih.gov/geo/series/{stub}/{gse}/suppl/filelist.txt") or ""
    return [{"name": p[1], "size": int(p[3]) if p[3].isdigit() else None, "kind": p[0]}
            for p in (l.split("\t") for l in txt.splitlines()[1:]) if len(p) >= 4 and p[0] in ("File", "Archive")]

def geo_samples(gse):
    samples, cur = [], None
    for line in (get(f"https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={gse}&targ=gsm&form=text&view=brief") or "").splitlines():
        if line.startswith("^SAMPLE"):
            cur = {"gsm": line.split("=")[1].strip(), "chars": []}; samples.append(cur)
        elif cur and "=" in line:
            f, v = line.split("=", 1); v = v.strip()
            if f.strip() == "!Sample_characteristics_ch1": cur["chars"].append(v)
            elif f.strip() in ("!Sample_title", "!Sample_source_name_ch1", "!Sample_organism_ch1", "!Sample_library_strategy"):
                cur[f.strip()[8:]] = v
    return samples

out = []
for key, plat, dep in studies:
    entry = {"key": key, "platform": plat, "deposit": dep, "repos": []}
    seen = set()
    for repo, acc, url in links.get(key, []):
        s = f"{acc or ''} {url or ''}"
        m = re.search(r"GSE\d+", s)
        z = re.search(r"zenodo\.(\d+)|zenodo\.org/records?/(\d+)", s, re.I)
        if m and m.group(0) not in seen:
            gse = m.group(0); seen.add(gse)
            entry["repos"].append({"repo": "GEO", "acc": gse, "files": geo_files(gse), "samples": geo_samples(gse)})
            time.sleep(0.4)
        elif z and (z.group(1) or z.group(2)) not in seen:
            rid = z.group(1) or z.group(2); seen.add(rid)
            try: files = [{"name": f["key"], "size": f.get("size"), "kind": "File"} for f in json.loads(get(f"https://zenodo.org/api/records/{rid}") or "{}").get("files", [])]
            except Exception: files = []
            entry["repos"].append({"repo": "Zenodo", "acc": rid, "files": files, "samples": []})
        elif not m and not z:
            entry["repos"].append({"repo": repo, "acc": acc, "url": url, "files": [], "samples": [], "todo": "manual"})
    out.append(entry)
    print(f"{key} {plat}: " + ", ".join(f"{r['repo']}:{r['acc']}({len(r['files'])}f,{len(r['samples'])}s)" for r in entry["repos"]), file=sys.stderr, flush=True)
json.dump(out, open(OUT, "w"), indent=1)
