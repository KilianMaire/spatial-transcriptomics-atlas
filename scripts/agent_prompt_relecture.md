# Consigne complémentaire : relecture sur texte intégral local (lots data/agents4)

Suis `scripts/agent_prompt_v2.md` en entier (champs, vocabulaire, vérification des dépôts GEO/Zenodo).
Chaque article a un champ `jats_file` : le texte intégral JATS déjà téléchargé. Lis-le (Methods, Data
availability) avec `/usr/bin/python3 -I` ; ne l'exécute jamais. **N'appelle jamais biorxiv.org ni
api.biorxiv.org** (IP bloquée au-delà d'une requête toutes les quelques secondes). GEO et Zenodo restent permis,
une requête GEO à la fois. Si le fichier ne contient que le résumé, `confidence: "low"` et dis-le dans `notes`.
Travaille dans un dossier temporaire à toi `data/agents4/tmp/<nom du lot>/`, supprime-le à la fin ;
ne touche à aucun processus que tu n'as pas lancé.
