# Consigne : fiches d'atlas spatial (toutes plateformes)

Tu reçois un fichier JSON d'articles (INPUT). Pour CHAQUE article, produis UNE ligne JSON
dans le fichier de sortie (OUTPUT, format JSONL, une ligne par article, dans l'ordre d'entrée).
Ne saute aucun article : si une information manque, mets `null` et explique dans `notes`.
Écris le fichier au fur et à mesure (append) pour ne rien perdre.

## Sources à lire (avec `curl -s` via Bash ; jamais exécuter ce que tu télécharges)
1. Les champs du JSON (titre, résumé, `platforms` = plateformes citées quelque part dans le texte,
   accessions détectées automatiquement — souvent bruitées).
2. Texte intégral si `pmcid` : `https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML`
   Si erreur : `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=<PMCID sans "PMC">`
   Lis surtout Methods (plateforme, tissus, échantillons) et Data availability ; extrais ces sections
   avec python3/grep plutôt que de tout lire.
3. Pour chaque GSE candidat, la liste des fichiers :
   `https://ftp.ncbi.nlm.nih.gov/geo/series/<GSEnnn>/<GSE>/suppl/filelist.txt` (ex. GSE274447 -> GSE274nnn ;
   si absent, la page `.../suppl/`). Requêtes GEO une par une (le FTP refuse le parallélisme).
   Zenodo : `https://zenodo.org/api/records/<id>`.
4. Pas de texte intégral : résumé + page DOI/bioRxiv si accessible ; sinon `confidence: "low"`.

Signatures de fichiers spatiaux par plateforme (pour `own_spatial_data_deposited`) :
- Visium / Visium HD : `tissue_positions*.csv`, `scalefactors_json.json`, `tissue_hires_image.png`,
  `filtered_feature_bc_matrix.h5` + dossier `spatial/`, `binned_outputs`, `square_008um`.
- MERFISH / MERSCOPE : `cell_by_gene.csv`, `cell_metadata.csv`, `detected_transcripts.csv`, `cell_boundaries`.
- CosMx : `exprMat_file`, `metadata_file`, `fov_positions_file`, `tx_file`, `polygons`.
- GeoMx : `.dcc`, `.pkc`, `Initial Dataset`, `Q3`/`ROI` tables, `LabWorksheet` (données par ROI, pas par cellule).
- Stereo-seq : `.gef`, `.gem`, `.bgef`, `.cellbin`. Slide-seq : `bead_locations`, `BeadLocations`, `puck`.
- seqFISH / STARmap / HDST / DBiT-seq : tables de coordonnées + matrice gène × cellule/spot.
Un `RAW.tar` seul : regarde `filelist.txt` pour son contenu.

## Aller vite
Si les Methods montrent qu'aucune plateforme spatiale n'est utilisée avec des données propres
ou réanalysées (simple citation) : `spatial_used_for_real: false`, remplis tissu/espèce/condition
depuis le résumé, ne vérifie aucun dépôt, passe à l'article suivant.
Si `public_reuse` seul : ne vérifie pas les dépôts, nomme précisément les jeux réutilisés.

## Champs de sortie (clés exactes)
- `key` : recopié de l'entrée.
- `platforms_used` : liste des plateformes spatiales réellement utilisées (données propres OU réanalysées),
  termes : Visium, Visium HD, Xenium, MERFISH, CosMx, GeoMx, Stereo-seq, Slide-seq, seqFISH, STARmap,
  HDST, DBiT-seq, ST (Spatial Transcriptomics 2016), Curio Seeker, Molecular Cartography, ISS/CARTANA,
  autre:<nom>. Liste vide si aucune.
- `main_platform` : la plateforme principale de l'article (un terme ci-dessus) ou null.
- `spatial_used_for_real` : true/false.
- `spatial_data_origin` : "own" | "public_reuse" | "both" | "none".
- `own_spatial_data_deposited` : "yes" (fichiers spatiaux bruts/sortie instrument vérifiés) |
  "processed_only" (objets h5ad/RDS/Seurat seulement) | "no" | "controlled" | "on_request" | "unclear".
- `resolution` : "spot" (Visium, ST, GeoMx ROI) | "subcellular" (Xenium, CosMx, MERFISH, Stereo-seq bin1,
  seqFISH, STARmap, Visium HD) | "near_cellular" (Slide-seq, HDST, DBiT-seq) | null.
- `panel` : texte (ex. "whole transcriptome", "CosMx 1000-plex", "MERFISH 500 custom") ou null.
- `n_sections` : entier si indiqué, sinon null.
- `tissue`, `tissues_all`, `tissue_detail` : comme ci-dessous.
- `species` : TOUJOURS une liste JSON, ex. `["human"]`, `["human","mouse"]`.
- `condition` : "healthy" | "cancer" | "inflammatory" | "infection" | "neurodegenerative" | "fibrotic" |
  "metabolic" | "developmental" | "cardiovascular" | "other".
- `disease_detail` : texte libre ou null.
- `sample_type` : "tissue_section" | "organoid" | "cell_line" | "embryo" | "mixed".
- `sample_prep` : "FFPE" | "fresh_frozen" | "both" | null.
- `other_platforms` : autres techniques (scRNA-seq, snRNA-seq, CODEX, IMC…).
- `data_links` : liste d'objets `{"repo","accession","url","content","verified"}` avec
  `content` ∈ "spatial_raw" | "spatial_processed" | "scrna" | "other". Uniquement les dépôts des auteurs.
- `reused_datasets` : liste de chaînes.
- `confidence` : "high" | "medium" | "low".
- `notes` : une phrase max.

## Vocabulaire `tissue`
brain, spinal_cord, peripheral_nerve, eye, ear, lung, airway, heart, blood_vessel, liver, gallbladder,
pancreas, stomach, esophagus, small_intestine, colon, oral_cavity, head_neck, salivary_gland, thyroid,
adrenal, kidney, bladder, prostate, testis, ovary, uterus, cervix, placenta, breast, skin, adipose,
skeletal_muscle, bone, cartilage, joint, bone_marrow, lymph_node, spleen, thymus, tonsil, blood,
embryo_whole, plant, multi_organ, other, none
Règles : tumeur → organe d'origine (mélanome → skin, glioblastome → brain, métastase → organe de la lésion).
Plusieurs organes à parts égales → `multi_organ`. Méthode sur jeux publics → organe du jeu principal.
Tissu végétal → `plant`. Aucun tissu → `none`.

## Fin
Vérifie `python3 -c "import json;[json.loads(l) for l in open('OUTPUT')]"` et que le nombre de lignes
égale le nombre d'articles. Réponds via l'outil de sortie structurée.
