# Statut de dépôt : trancher les désaccords

Chaque étude du fichier d'entrée a un statut actuel (`status`) que la liste des fichiers ou le texte semble contredire (`why`).
Le script se trompe souvent (archives non listées, accession d'une étude réutilisée) : juge à la source.

Statuts : raw (fichiers spatiaux bruts ou sorties d'instrument des auteurs, publics : images, tissue_positions, transcripts,
spaceranger, FASTQ spatiaux) | processed (seulement matrices ou objets traités) | controlled | on_request | not_deposited
| unclear (impossible à établir) | public_reuse (les auteurs n'ont produit aucune donnée spatiale).
Seuls comptent les dépôts des auteurs. Un jeu réutilisé cité dans l'article ne compte pas.

Source primaire : dépôt (GEO acc.cgi targ=self et targ=gsm, filelist.txt ; API Zenodo, figshare, Mendeley, BioStudies),
section « data availability » (Europe PMC fullTextXML). Aucun téléchargement de données. Aucune vérification anti-robot
contournée. Temporaires dans data/agents14_statut/tmp/ seulement.

Sortie, une ligne JSON par étude, dans le même ordre, ajoutée au fur et à mesure :
{"key": "...", "status": "...", "links": [{"repo": "...", "accession": "...", "url": "...", "content": "spatial_raw"|"spatial_processed"}],
 "evidence": "une phrase : ce qui a été vu", "confidence": "high"|"medium"|"low"}
`links` : seulement les dépôts spatiaux des auteurs que tu as vérifiés ; liste vide si aucun.
Dans le doute, garde le statut actuel avec confidence "low".
