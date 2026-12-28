# Plateforme, tissu et espèce des données DÉPOSÉES

Pour chaque étude du fichier d'entrée, réponds à une seule question : que contiennent réellement les données spatiales
que les auteurs ont eux-mêmes déposées ? Les jeux publics réutilisés (10x, études d'autrui) ne comptent pas.

Source primaire seulement : la fiche et la liste d'échantillons / fichiers du dépôt (GEO : acc.cgi?acc=GSExxx&targ=self&form=text&view=brief
puis targ=gsm ; Zenodo, figshare, BioStudies, Mendeley : leurs API), et la section « data availability » de l'article
(Europe PMC fullTextXML). Ne télécharge aucun fichier de données. Ne contourne aucune vérification anti-robot.
Textes temporaires dans data/agents13_depot/tmp/ seulement.

Sortie : une ligne JSON par étude, dans le même ordre, dans le fichier de sortie :
{"key": "...", "own_deposit": true|false, "deposited_platforms": ["Visium"], "deposited_tissues": ["lung"],
 "deposited_species": ["mouse"], "evidence": "accession + ce qui a été vu, une phrase", "confidence": "high"|"medium"|"low"}

- platforms : uniquement dans la liste platforms_listed (ou un nom de plateforme évident absent de la liste).
- tissues : vocabulaire de tissues_listed (lung, skin, brain, lymph_node, ...).
- own_deposit = false si aucun des dépôts liés n'est celui des auteurs (réanalyse) : listes vides.
- Si tu ne peux pas ouvrir le dépôt, confidence "low" et ne devine pas : listes vides.
- Écris la sortie au fur et à mesure (ajout ligne par ligne).
