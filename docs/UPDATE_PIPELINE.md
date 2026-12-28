# How the atlas is kept up to date

The atlas is updated by deterministic scripts and by language-model agents that read sources. Scripts find papers,
download text, flag contradictions, merge records and publish. Agents do the two steps that need reading: filling a
record, and deciding a deposit status that the repository listing contradicts. A scheduled task prepares an update once a
month; a person reviews the summary before anything is published.

```mermaid
flowchart TD
  H["1. Harvest<br/>update.py, preprints.py, add_dois.py"] --> F["2. Full text and prefilter<br/>prefilter.py, fetch_jats.py"]
  F --> R["3. Reading agents<br/>one JSON record per paper"]
  R --> L["4. Load and merge<br/>load_atlas.py"]
  L --> C["5. Repository check<br/>agents14_statut/check.py"]
  C -->|disagreement| J["6. Judging agents<br/>status decided at source"]
  C -->|agreement| E
  J --> E["7. Export<br/>export_site.py, build_pages.py"]
  E --> P["8. Publish<br/>website, API, MCP, Zenodo"]
```

## Steps

| Step | Who | Command or instructions | Writes |
|---|---|---|---|
| 1. New papers since a date | script | `scripts/update.py data/spatial.db YYYY-MM-DD` | `papers`, list of new keys |
| 1. Preprint versions and published DOIs | script | `scripts/preprints.py data/spatial.db` | `preprint_status` |
| 2. Keep papers naming a platform or a repository | script | `scripts/prefilter.py data/spatial.db texts/ keys.json` | selection |
| 2. Preprint full text, one file at a time | script | `scripts/fetch_jats.py data/spatial.db keys.json` | `data/preprints/jats/` |
| 3. Read each paper | agents, in batches | `scripts/agent_prompt_v2.md`, `scripts/agent_prompt_preprints.md` | `data/<run>/out/*.jsonl` |
| 4. Load, group preprint with published version | script | `scripts/load_atlas.py data/spatial.db data/*/out` in run order | `atlas_*` tables |
| 5. Compare statuses with repository file lists | script | `data/agents14_statut/check.py` | candidates |
| 6. Judge the candidates | agents | `data/agents14_statut/consigne.md` | verdicts |
| 7. Apply verdicts, keep stable study IDs | script | `scripts/export_site.py`, `scripts/build_pages.py` | `site/` |
| 8. Publish | person | `npx wrangler deploy`, `scripts/indexnow.py`, `scripts/export_zenodo.py` | website, Zenodo version |

## Rules the agents follow

- The source of a record is the article or the repository, never another catalogue.
- Only the authors' own deposits count; a reused public dataset does not make a study open.
- No data file is downloaded, and no anti-bot check is bypassed.
- A verdict with low confidence does not change a record.
- A study is never marked downloadable without a link.
- Every record keeps its atlas ID (`data/atlas_ids.csv`) across updates.

## What is checked, and what is not

Blind re-judging by a second agent is run on samples of each pass before it is applied. In one pass, a smaller model
proposed status changes that a blind check confirmed in 24 of 40 cases, so only verdicts from the stronger model were
applied. No human has validated the annotations.
