# Ce que Kilian doit décider avant de soumettre

État au 2026-12-28 (soir) : manuscrit, figures et PDF recalculés sur l'atlas final (version 2026-12-28, statuts de dépôt rejugés, échantillon aléatoire compris).

## À décider ou à faire

1. **Le message principal a encore changé.** 49,4 % (47,3 à 51,7), et non plus 48,1 %, après rejugement de l'échantillon. L'intervalle contient 50 % : le texte dit « about half ».
2. **Échantillon de 300 rejugé** (`random_sample/rejudged.jsonl`). Passe 1 (script) : 11 signalés, 2 statuts changés, 16 à 18 publics, estimation 48,5 % (46,5 à 50,7). Passe 2 (fiches sans liste lisible, texte lu directement par Sonnet, sans Haiku) : 76 textes, 5 statuts changés, 18 à 22 publics, estimation 49,4 %. Les lignes de la passe 2 commencent par « second pass: » si tu préfères t'en tenir à la passe 1. Non fait sur l'échantillon : la relecture des dépôts (plateforme, tissu, réutilisation).
3. **Estimation pondérée et études du catalogue.** Elle compte les 63 articles trouvés par SpatialData-DB (le manuscrit le dit maintenant), pas la colonne « Articles read ». Sans eux : 48,7 % (46,6 à 51,0), humain 40,2 %, souris 63,4 %. À choisir.
4. **Comparaison des 120 fiches.** Les taux d'erreur sont ceux de l'atlas avant revérification (commit 0fbb824) : 8 statuts sur 120 ont changé depuis, dont 7 rejoignent maintenant la relecture. R045 et R048 demandent un nouvel arbitrage avant de pouvoir recalculer. Ne pas lancer `compare.py score` tel quel : l'ordre A/B est tiré sur la liste des désaccords, les anciens verdicts seraient mal attribués.
5. **SpatialData-DB.** La référence 14 dit « release of 22 December », la partie Methods « release of 27 December ». À vérifier.
6. **Financement.** Réglé : aucun financement spécifique, travail de KIMA Holding.
7. **Lire le manuscrit.** Il déclare que l'auteur est responsable du contenu.
8. **Validation humaine.** Aucune. `review/sheet.csv` contient les 120 fiches avec des colonnes vides.
9. **Zenodo et GitHub.** Zenodo sert encore la version du 2026-11-20 et `exports/preprint/` n'est pas commité.
10. **Licence bioRxiv** proposée : CC BY 4.0, irrévocable.

## Comment recalculer

```
/usr/bin/python3 exports/preprint/figures.py
/usr/bin/python3 -I exports/preprint/estimate.py
/usr/bin/python3 -I exports/preprint/sensitivity.py
/usr/bin/python3 -I exports/preprint/build_pdf.py
```
La figure 1a est maintenant dessinée par `figures.py` (`pipeline_biotraxion.png` n'est plus utilisé). Les chiffres de `manuscript.md` se reportent à la main.
Les chiffres de la revérification (571, 341, 29/30, 34/36, 1 970, 813, 819, 24/40) viennent de `data/agents14_statut/` et `data/agents15_haiku/`.
