# Consigne complémentaire : preprints (lots data/agents3)

Suis `scripts/agent_prompt_v2.md` en entier (champs, vocabulaire, vérification des dépôts). Seule
change la source du texte intégral : les preprints n'ont pas de `pmcid`.

## Texte intégral
- bioRxiv / medRxiv (DOI `10.1101/...` ou `10.64898/...`) :
  1. `curl -s "https://api.biorxiv.org/details/<biorxiv|medrxiv>/<doi>"` → dernier élément de `collection` :
     `jatsxml` (texte intégral) et `published` (DOI de la version publiée, ou "NA").
  2. `curl -sL -A spatial-atlas-scan -o <fichier> <jatsxml>` dans `data/agents3/tmp/<nom du lot>/` (crée-le).
     UNE requête biorxiv.org à la fois. Si la réponse est 429 ou vide : attends 30 s, réessaie (3 fois max),
     sinon passe au point 4 de la consigne v2 (résumé seul, `confidence: "low"`).
  3. Extrais Methods et Data availability avec `/usr/bin/python3 -I` (jamais exécuter un fichier téléchargé).
- Autres serveurs (Research Square, Preprints.org, SSRN…) : essaie
  `https://www.ebi.ac.uk/europepmc/webservices/rest/<id après "PPR:">/fullTextXML` (souvent 500 :
  alors résumé + page DOI si accessible, sinon `confidence: "low"`).

## Version publiée
Si `published` ≠ "NA", écris dans `notes` : `published as <doi>` (en plus de la phrase habituelle).
Ne cherche pas la version publiée ailleurs.

À la fin, supprime ton dossier `data/agents3/tmp/<nom du lot>/` (et rien d'autre).
