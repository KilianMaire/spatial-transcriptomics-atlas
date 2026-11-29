# Consigne : fiches d'atlas spatial (Xenium)

Tu reçois un fichier JSON d'articles (INPUT). Pour CHAQUE article, produis UNE ligne JSON
dans le fichier de sortie (OUTPUT, format JSONL, une ligne par article, dans l'ordre d'entrée).
Ne saute aucun article : si une information manque, mets `null` et explique dans `notes`.

## Sources à lire (dans cet ordre, avec `curl -s` via Bash ; jamais exécuter ce que tu télécharges)
1. Les champs du JSON (titre, résumé, accessions détectées automatiquement — souvent bruitées).
2. Texte intégral si `pmcid` : `https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML`
   Lis surtout : Methods (plateforme, panel, tissus, échantillons) et Data availability.
   Pour aller vite : extrais ces sections avec python3/grep plutôt que de tout lire.
3. Pour chaque GSE candidat : `https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=<GSE>&targ=self&form=text&view=brief`
   puis la liste des fichiers : `https://ftp.ncbi.nlm.nih.gov/geo/series/<GSEnnn>nnn/<GSE>/suppl/`
   (ex. GSE274447 -> GSE274nnn). Vérifie qu'il y a des fichiers Xenium (outs, transcripts.parquet,
   cell_feature_matrix, experiment.xenium, morphology*.ome.tif, ou archive les contenant).
   Pour Zenodo : `https://zenodo.org/api/records/<id>` (liste des fichiers).
   Si Europe PMC renvoie une erreur : `https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json/<PMCID>/unicode`.
4. Pas de texte intégral (pas de pmcid) : utilise le résumé + la page DOI si accessible ; sinon `confidence: "low"`.

## Aller vite
Si les Methods montrent que Xenium n'est que cité (`xenium_used_for_real: false`), ne vérifie aucun dépôt :
remplis tissu/espèce/condition depuis le résumé et passe à l'article suivant.
Si `public_reuse` seul : ne vérifie pas les dépôts, mais nomme précisément le jeu réutilisé dans `reused_datasets`.

## Champs de sortie (clés exactes)
- `key` : recopié de l'entrée.
- `tissue` : UN terme du vocabulaire ci-dessous (organe principal étudié en Xenium).
- `tissues_all` : liste de tous les termes du vocabulaire concernés.
- `tissue_detail` : texte libre précis (ex. "hippocampus CA1", "lung adenocarcinoma, tumour core + margin").
- `species` : TOUJOURS une liste JSON, ex. `["human"]`, `["human","mouse"]` (termes : human, mouse, rat, macaque, zebrafish, pig, ou le nom latin).
- `condition` : "healthy" | "cancer" | "inflammatory" | "infection" | "neurodegenerative" | "fibrotic" | "metabolic" | "developmental" | "cardiovascular" | "other".
- `disease_detail` : texte libre (ex. "pancreatic ductal adenocarcinoma") ou null.
- `sample_type` : "tissue_section" | "organoid" | "cell_line" | "embryo" | "mixed".
- `sample_prep` : "FFPE" | "fresh_frozen" | "both" | null.
- `xenium_panel` : texte (ex. "Human Multi-Tissue and Cancer (377) + 100 custom", "Prime 5K", "custom 300") ou null.
- `n_xenium_sections` : entier si indiqué, sinon null.
- `other_platforms` : liste (Visium, Visium HD, CosMx, MERFISH, scRNA-seq, snRNA-seq, CODEX…).
- `xenium_used_for_real` : true si l'article génère ou analyse vraiment des données Xenium ; false si Xenium n'est que cité.
- `xenium_data_origin` : "own" (données produites par les auteurs) | "public_reuse" (jeu public réanalysé, ex. démo 10x) | "both" | "none".
- `own_xenium_data_deposited` : "yes" (fichiers Xenium vérifiés dans le dépôt) | "processed_only" (matrices/objets seulement) | "no" | "controlled" | "on_request" | "unclear".
- `data_links` : liste d'objets `{"repo": "...", "accession": "...", "url": "...", "content": "xenium_raw|xenium_processed|scrna|other", "verified": true/false}`.
  N'y mets QUE des dépôts des auteurs ; les jeux réutilisés vont dans `reused_datasets`.
- `reused_datasets` : liste de chaînes (ex. "10x Xenium FFPE human breast demo", "GSE134355").
- `confidence` : "high" | "medium" | "low".
- `notes` : une phrase max.

## Vocabulaire `tissue`
brain, spinal_cord, peripheral_nerve, eye, ear, lung, airway, heart, blood_vessel, liver, gallbladder,
pancreas, stomach, esophagus, small_intestine, colon, oral_cavity, head_neck, salivary_gland, thyroid,
adrenal, kidney, bladder, prostate, testis, ovary, uterus, cervix, placenta, breast, skin, adipose,
skeletal_muscle, bone, cartilage, joint, bone_marrow, lymph_node, spleen, thymus, tonsil, blood,
embryo_whole, multi_organ, other, none

Règles : tumeur → organe d'origine (ex. mélanome → skin, glioblastome → brain, métastase → organe
de la lésion analysée). Plusieurs organes à parts égales → `multi_organ`. Article de méthode sur
jeux publics → organe du jeu principal. Aucun tissu → `none`.

## Fin
Quand le fichier OUTPUT a autant de lignes que d'articles en entrée, vérifie-le avec
`python3 -c "import json;[json.loads(l) for l in open('OUTPUT')]"` puis réponds seulement :
"OK <n> lignes" et les 3 difficultés les plus fréquentes rencontrées (une ligne chacune).
