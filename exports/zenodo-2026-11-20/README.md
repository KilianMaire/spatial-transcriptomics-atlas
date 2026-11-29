# Spatial Transcriptomics Data Atlas: snapshot 2026-11-20

A curated index of published spatial transcriptomics studies and of the spatial data their authors deposited.
Online, with filters, REST API and MCP server: https://spatial.kilianmaire.com

**Cite as:** Maire, K. (2026). Spatial Transcriptomics Data Atlas [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24391974

Licence: CC BY 4.0. Attribution is required in any work, document, figure, dataset, code or application that uses this atlas,
its API or its MCP server. Rights holder: KIMA Holding.

## Contents
- `atlas.json`: one record per study (5,520 studies), as served by the website. Short keys, expanded below.
- `spatial_atlas_studies.csv`: same records as a flat table (list fields joined with `; `).
- `CITATION.cff`: citation metadata.

## Method
Candidate papers were retrieved from Europe PMC full text (spatial transcriptomics terms and platform names), bioRxiv/medRxiv
and NCBI GEO. Each paper was read by a language-model agent, which recorded the fields below and checked repository file lists
(GEO, Zenodo, others) for deposited spatial data. Preprints and their published versions are grouped as one study.
Fields were extracted automatically: verify the data links before relying on them. `confidence = low` means the record was
filled from the abstract only.

## Fields (CSV name / JSON key)
| Field | Key | Description |
|---|---|---|
| id | k | Europe PMC key (`MED:` PubMed, `PMC:`, `PPR:` preprint) |
| title, doi, pmid, pmcid, journal, year | t, doi, pmid, pmc, j, y | Bibliographic data |
| preprint | pre | 1 if the representative record is a preprint |
| platforms / main_platform | pl / mp | Spatial platforms actually used (own or reanalysed data) |
| resolution | res | spot, near_cellular or subcellular |
| panel, n_sections | pan, ns | Gene panel; number of sections when reported |
| tissue / tissues_all / tissue_detail | ti / tia / td | Main organ (controlled vocabulary), all organs, free text |
| species | sp | e.g. human, mouse |
| condition / disease_detail | c / dd | healthy, cancer, inflammatory, infection, neurodegenerative, fibrotic, metabolic, developmental, cardiovascular, other |
| sample_type, sample_prep | st, prep | tissue_section, organoid…; FFPE, fresh_frozen, both |
| other_platforms, reused_datasets | op, ru | Other techniques; public datasets reused |
| data_status | s | raw (instrument-level spatial files seen), processed (matrices/objects only), controlled, on_request, not_deposited, public_reuse, unclear, not_used |
| confidence, notes | cf, no | Agent confidence; one-sentence note |
| data links | l | JSON: `[repository, accession, url, content, verified]`, content = spatial_raw, spatial_processed or scrna |
