# Statut de dépôt, à partir du texte fourni

Pour chaque étude du fichier d'entrée, lis `data_availability` (et `abstract`) et dis ce que les AUTEURS ont fait de leurs
propres données spatiales. N'ouvre aucune page web : tout est dans le fichier. N'écris aucun script qui décide à ta place.

Statuts : raw (dépôt public de données spatiales brutes des auteurs : images, sorties d'instrument, FASTQ) |
processed (dépôt public de matrices ou d'objets seulement) | controlled (accès contrôlé : dbGaP, EGA, GSA-Human…) |
on_request (sur demande aux auteurs) | not_deposited (le texte dit que les données sont dans l'article ou ne donne aucun dépôt
pour les données spatiales) | unclear (impossible à dire) | public_reuse (aucune donnée spatiale produite par les auteurs).
Un jeu public réutilisé ne compte pas. Un dépôt de scRNA-seq seul ne compte pas pour les données spatiales.
Si le texte ne permet pas de distinguer raw de processed, garde le statut actuel.

Une ligne JSON par étude, dans l'ordre :
{"key": "...", "status": "...", "quote": "phrase copiée mot pour mot depuis data_availability", "confidence": "high"|"medium"|"low"}
`high` seulement si la citation établit clairement le statut. Sans citation, status = statut actuel et confidence "low".
