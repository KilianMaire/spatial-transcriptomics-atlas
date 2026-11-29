"""Choisit, par étude, les fichiers indispensables à un atlas cellule/spot : matrice + coordonnées + métadonnées.
Sortie : manifest.tsv (key, platform, repo, acc, gsm, file, size, url, mode) ; mode = direct ou bundle (extraction en flux)."""
import json, re, sys
inv = json.load(open(sys.argv[1])); out = open(sys.argv[2], "w")
LUNG = re.compile(r"lung|pulm|alveol|bronch|airway|trache|nsclc|luad|lusc|ipf|copd|ards|pleura|mesothel|asthma|fibros", re.I)
KEEP = re.compile(r"(filtered_feature_bc_matrix|cell_feature_matrix|matrix\.mtx|barcodes\.tsv|features\.tsv|genes\.tsv"
                  r"|tissue_positions|scalefactors|tissue_lowres|cells\.(csv|parquet)|exprmat|metadata_file|fov_positions"
                  r"|cell_by_gene|cell_metadata|\.h5ad|\.rds|\.h5$|bead_locations|coords|spatial\.(csv|txt))", re.I)
DROP = re.compile(r"_raw\.tar$|morphology|\.ome\.|brightfield|cytassist|transcripts|_tx_file|\.cloupe|hires|raw_feature", re.I)
BUNDLE = re.compile(r"output.*\.(tar\.gz|tgz|zip)$|\.(tar\.gz|tgz|tar|zip)$", re.I)
seen = set(); out.write("key\tplatform\trepo\tacc\tgsm\tfile\tsize\turl\tmode\n")
for e in inv:
    for r in e["repos"]:
        lung = {s["gsm"]: bool(LUNG.search(" ".join([s.get("title",""), s.get("source_name_ch1",""), *s["chars"]]))) for s in r["samples"]}
        for f in r["files"]:
            n = f["name"]
            if n in seen or DROP.search(n): continue
            m = re.match(r"(GSM\d+)", n); gsm = m.group(1) if m else ""
            if gsm in lung and not lung[gsm] and not LUNG.search(n): continue
            if r["repo"] == "Zenodo" and not LUNG.search(n) and len(r["files"]) > 3 and re.search(r"brain|breast|lymphoma|ovar|colorect|liver|spinal|alzheim|kidney|skin|tonsil", n, re.I): continue
            mode = "direct" if KEEP.search(n) else ("bundle" if BUNDLE.search(n) else None)
            if not mode: continue
            seen.add(n)
            if r["repo"] == "GEO":
                stub = re.sub(r"\d{1,3}$", "nnn", r["acc"]); gstub = re.sub(r"\d{1,3}$", "nnn", gsm)
                url = f"https://ftp.ncbi.nlm.nih.gov/geo/" + (f"samples/{gstub}/{gsm}/suppl/{n}" if gsm else f"series/{stub}/{r['acc']}/suppl/{n}")
            else:
                url = f"https://zenodo.org/records/{r['acc']}/files/{n}?download=1"
            out.write(f"{e['key']}\t{e['platform']}\t{r['repo']}\t{r['acc']}\t{gsm}\t{n}\t{f['size'] or 0}\t{url}\t{mode}\n")
