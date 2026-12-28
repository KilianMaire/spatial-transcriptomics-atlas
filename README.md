# Spatial Transcriptomics Data Atlas

Open catalogue of published spatial transcriptomics studies (Visium, Visium HD, Xenium, MERFISH, CosMx, GeoMx, Stereo-seq, Slide-seq and others), annotated by tissue, species, condition and platform, with links to the data the authors deposited. The unit is the study, and each one records whether its own spatial data are deposited, controlled, on request or not deposited.

- Website: https://spatial.kilianmaire.com
- REST API: https://spatial.kilianmaire.com/api ([OpenAPI](https://spatial.kilianmaire.com/openapi.json))
- MCP server: https://spatial.kilianmaire.com/mcp (streamable HTTP, no key)
- Full data: https://spatial.kilianmaire.com/data/atlas.json
- Cite: https://doi.org/10.5281/zenodo.24391974
- Licence: data CC BY 4.0, code MIT

The notes below are the maintainer's build notes, in French.

---

# Atlas des publications de transcriptomique spatiale

Construit le 2026-11-13 à partir d'Europe PMC (texte intégral), NCBI GEO, puis lecture article par article (agents Sonnet) : 722 papiers Xenium puis 3 990 papiers des autres plateformes nommées (4 712 fiches, 4 596 études).

## Fichiers
- `data/spatial.db` — base SQLite (tout).
- `exports/spatial_atlas_downloadable.csv` — 1 507 études avec données spatiales propres téléchargeables (1 185 brutes, 322 traitées).
- `exports/spatial_atlas_all.csv` — les 4 712 fiches lues.
- `exports/spatial_atlas_by_tissue.csv`, `exports/spatial_atlas_by_tissue_platform.csv` — résumés.
- `data/open_data_papers.csv`, `data/all_papers.csv` — corpus spatial complet (38 191 papiers, non lus).

## Tables et vues
| Objet | Contenu |
|---|---|
| `papers` | 38 191 papiers spatiaux (métadonnées, résumé) |
| `paper_platforms` | plateforme(s) citée(s) dans le texte intégral |
| `data_links` / `paper_data` / `open_data_papers` | disponibilité des données détectée automatiquement |
| `geo_series` | 3 183 séries GEO spatiales |
| `atlas` | fiche lue par agent : plateforme, résolution, tissu, espèce, condition, panel, dépôt, lien |
| `atlas_platforms` | plateformes réellement utilisées par fiche |
| `atlas_downloadable` | données spatiales propres + déposées (brut ou traité) |
| `atlas_studies_downloadable` | idem, dédoublonné preprint/publié |
| `atlas_by_tissue`, `atlas_by_tissue_platform` | comptes par organe (et plateforme) |

## Exemples
```sql
-- Poumon humain, cancer, Xenium brut téléchargeable
SELECT title, panel, spatial_download FROM atlas_studies_downloadable
WHERE tissue = 'lung' AND species LIKE '%human%' AND condition = 'cancer'
  AND main_platform = 'Xenium' AND own_spatial_data_deposited = 'yes';

-- Tous les tissus touchés (pas seulement le principal)
SELECT a.title, a.spatial_download FROM atlas_studies_downloadable a
JOIN atlas_tissues t USING (key) WHERE t.tissue = 'lymph_node';

-- Panels 5K
SELECT tissue, main_platform, title, spatial_download FROM atlas_studies_downloadable
WHERE resolution = 'subcellular' AND panel LIKE '%5K%';
```

## Reconstruire
```
/usr/bin/python3 -I scripts/build.py data/spatial.db
/usr/bin/python3 -I scripts/data_access.py data/spatial.db
/usr/bin/python3 -I scripts/load_atlas.py data/spatial.db data/agents/out data/agents2/out
```
Consignes des agents : `scripts/agent_prompt.md` (Xenium), `scripts/agent_prompt_v2.md` (toutes plateformes).

## Site web (statique, pour Cloudflare Pages)
Dossier `site/` : `index.html`, `style.css`, `app.js`, `data/atlas.json` (une ligne par étude, sans résumés).
Régénérer les données après un rechargement de l'atlas :
```
/usr/bin/python3 -I scripts/export_site.py data/spatial.db site/data/atlas.json <date>
```
Aperçu local : `cd site && python3 -m http.server 8765` puis http://127.0.0.1:8765.
Cloudflare Pages : répertoire de sortie `site`, aucune commande de build.

## Preprints et mises à jour
- `scripts/preprints.py data/spatial.db` : métadonnées bioRxiv/medRxiv (version, DOI publié, lien JATS) -> `preprint_status`.
  Relancé, il ne revérifie que les preprints non encore publiés. `load_atlas.py` regroupe preprint et version publiée par ce DOI.
- `scripts/fetch_jats.py data/spatial.db keys.json` : texte intégral, UN fichier à la fois (biorxiv.org bloque l'IP
  au-delà). Les agents lisent ensuite les fichiers locaux (`scripts/agent_prompt_relecture.md`), sans appeler biorxiv.org.
- Lots : `data/agents3/` (preprints, consigne `agent_prompt_preprints.md`), `data/agents4/` (relecture sur texte intégral).
  Charger tous les dossiers dans l'ordre ; une fiche d'un dossier plus tardif remplace la précédente :
  `load_atlas.py data/spatial.db data/agents/out data/agents2/out data/agents3/out data/agents4/out`
- Après le chargement, supprimer `data/preprints/` (textes intégraux) : ils ne servent qu'à la lecture.
- Après `export_site.py`, lancer `/usr/bin/python3 -I scripts/build_pages.py` : pages statiques pour les moteurs de recherche
  (`site/tissue/`, `site/platform/`, `site/study/` pour les études avec données déposées), `site/sitemap.xml` et bloc « Browse » de
  l'accueil. Puis mettre à jour à la main dans `site/index.html` les chiffres Open Graph et `dateModified`, et `npx wrangler deploy`.
- `site/google721e33e827676c20.html` valide la propriété Google Search Console : ne pas le supprimer.

## Mise à jour incrémentale et Zenodo (depuis le 2026-11-20)
- `scripts/update.py data/spatial.db AAAA-MM-JJ > data/new_<date>.json` : ajoute à `papers` les papiers indexés par Europe PMC depuis cette date
  et liste leurs clés. Lots suivants : `data/agents5/` (consigne v2 + preprints), à charger après les dossiers précédents.
- Citation : DOI de concept Zenodo `10.5281/zenodo.24391974` (toujours la dernière version), présent dans `worker.js`, `site/index.html`,
  `site/cgu.html`, `site/citation.bib`, `site/CITATION.cff` et `scripts/export_site.py`. À chaque grosse mise à jour : « New version » du
  dépôt https://zenodo.org/records/24391975 avec les fichiers de `exports/zenodo-<date>/` (le DOI cité ne change pas).
- Identifiants atlas `STA-nnnnn` : table `atlas_ids` (clé de papier -> identifiant), remplie par `export_site.py`. Ne jamais vider
  cette table : les identifiants sont publics et cités. Une étude regroupée garde le plus petit identifiant de ses membres.
- Identifiant retiré par une fusion : table `atlas_aliases` (ancien -> nouveau), remplie par `export_site.py` et publiée dans
  `atlas.json` (`aliases`). L'API répond 301, le MCP et la recherche du site résolvent l'ancien identifiant. Une page `/study/…` dont
  l'adresse change se redirige à la main dans `site/_redirects`.

## Mise à jour du 2026-12-10 (lots data/agents9)
- `scripts/add_dois.py data/spatial.db dois.json` : ajoute les articles repérés par DOI (réseaux sociaux).
- `scripts/prefilter.py data/spatial.db data/agents9/jats keys.json…` : parmi les nouveaux papiers, ne garde pour lecture que ceux
  qui nomment une plateforme ou citent un dépôt. Consigne des agents : `scripts/agent_prompt_lot9.md`.
- bioRxiv/medRxiv renvoie désormais une vérification anti-robot (403) sur la plupart des JATS : ne pas la contourner, résumé seul.

## Usage de l'API et du MCP (depuis le 2026-12-18)
Le Worker compte chaque appel `/api*` et `/mcp` dans la base D1 `spatial-atlas-usage` (table `usage` : jour, surface `api`/`mcp`, nom, type de client, n).
Ni IP ni contenu de requête. Lecture : `npx wrangler d1 execute spatial-atlas-usage --remote --command "select ..."`.
Le type de client vient de l'user-agent : `bot`, `browser`, ou `other:<début de l'UA>` (clients MCP, scripts). Les pages statiques ne sont pas comptées (voir les analytics Cloudflare de la zone).
