"""Fabrique exports/zenodo-<date>/ à partir des données publiées (site/data/).
Usage : /usr/bin/python3 -I scripts/export_zenodo.py"""
import csv, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
atlas = json.loads((ROOT / "site/data/atlas.json").read_text())
ds = json.loads((ROOT / "site/data/datasets.json").read_text())
date, S, D = atlas["generated"], atlas["studies"], ds["datasets"]
out = ROOT / f"exports/zenodo-{date}"
out.mkdir(parents=True, exist_ok=True)
have = sum(s["s"] in ("raw", "processed") for s in S)

COLS = [("atlas_id", "id"), ("record_key", "k"), ("title", "t"), ("doi", "doi"), ("pmid", "pmid"), ("pmcid", "pmc"), ("journal", "j"), ("year", "y"),
        ("preprint", "pre"), ("platforms", "pl"), ("main_platform", "mp"), ("resolution", "res"), ("panel", "pan"), ("n_sections", "ns"),
        ("tissue", "ti"), ("tissues_all", "tia"), ("tissue_detail", "td"), ("species", "sp"), ("condition", "c"), ("disease_detail", "dd"),
        ("sample_type", "st"), ("sample_prep", "prep"), ("other_platforms", "op"), ("reused_datasets", "ru"), ("data_status", "s"),
        ("deposited_platforms", "dpl"), ("deposited_tissues", "dti"), ("deposited_species", "dsp"), ("confidence", "cf"), ("notes", "no")]
flat = lambda v: "; ".join(map(str, v)) if isinstance(v, list) else v
with open(out / "spatial_atlas_studies.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([c for c, _ in COLS] + ["data_links"])
    for s in S:
        w.writerow([flat(s.get(k)) for _, k in COLS] + [json.dumps(s["l"], ensure_ascii=False)])
keys = ["id", "title", "repository", "accession", "url", "license", "platforms", "species", "tissue", "tissues_all", "condition",
        "description", "spatial_files", "demo_10x", "cited_by_atlas_dois"]
with open(out / "datasets_without_publication.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(keys)
    for d in D:
        w.writerow([flat(d.get(k)) for k in keys])
shutil.copy(ROOT / "site/data/atlas.json", out / "atlas.json")
shutil.copy(ROOT / "site/data/datasets.json", out / "datasets.json")
(out / "CITATION.cff").write_text(f"""cff-version: 1.2.0
message: "If you use this atlas, its API or its MCP server, please cite it as below (CC BY 4.0 attribution)."
type: dataset
title: "Spatial Transcriptomics Data Atlas"
authors:
  - family-names: Maire
    given-names: Kilian
    orcid: "https://orcid.org/0009-0002-7266-3252"
    affiliation: "KIMA Holding, Toulouse, France"
doi: 10.5281/zenodo.24391974
url: "https://spatial.kilianmaire.com"
license: CC-BY-4.0
date-released: {date}
""")
(out / "README.md").write_text(f"""# Spatial Transcriptomics Data Atlas: snapshot {date}

A curated index of published spatial transcriptomics studies and of the spatial data their authors deposited.
Online, with filters, REST API and MCP server: https://spatial.kilianmaire.com

**Cite as:** Maire, K. (2026). Spatial Transcriptomics Data Atlas [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24391974

Licence of the annotations: CC BY 4.0. Rights holder: KIMA Holding. Each linked dataset keeps the licence of its repository.

## Contents
- `atlas.json`, `spatial_atlas_studies.csv`: {len(S):,} studies, {have:,} of them with their own downloadable spatial data.
- `datasets.json`, `datasets_without_publication.csv`: {len(D):,} public datasets with no associated article, listed apart and not counted as studies ({sum(d["demo_10x"] for d in D)} vendor demonstration datasets, whose files were not opened).
- `CITATION.cff`: citation metadata.

## Method
Candidate papers were retrieved from Europe PMC full text, bioRxiv and medRxiv; NCBI GEO series are attached to them.
Each paper was read by a language-model agent, which recorded the fields below and checked repository file lists for
deposited spatial data. Preprints and their published versions are grouped as one study. Fields were extracted
automatically: verify the data links before relying on them. No human has validated the annotations. Deposit statuses\nthat disagreed with repository file listings or data availability statements were judged again against the source by\nlanguage-model agents; records with no readable repository and no accessible statement keep their first reading.

`platforms`, `tissue` and `species` describe the study, including public datasets it reused.
`deposited_platforms`, `deposited_tissues` and `deposited_species`, when present, describe only the data the authors
deposited (re-read for studies naming several platforms). `data_status`: raw, processed, controlled, on_request,
not_deposited, public_reuse, unclear, not_used. `confidence = low` means the record was filled from the abstract only.
""")
print(out, len(S), "études", len(D), "jeux")
