# Bilan de l'étape 16 : évaluation et sécurité

Date : 18 décembre 2026. Statut : **partie logicielle terminée ; campagne humaine non réalisée.**

## Campagne de génération (preuve 172)

40 exercices pratiques générés par `qwen2.5:3b`, 20 par prompt, sur 11 objectifs. Commande : `python -m evaluation.campaign --par-configuration 20 --sortie results/etape_16/campagne_generation.json`.

| Issue | Prompt actuel | Rappel en fin de prompt |
|---|---|---|
| Cohérent (sortie = réponse annoncée) | 2 | 5 |
| Incohérent | 4 | 4 |
| Revue humaine | 7 | 6 |
| Aucun code | 7 | 5 |
| Cohérents si la réponse est recalculée | 6 | 9 |
| Recopies de l'exemple | 0 | 0 |

Décision : **prompt inchangé**. L'écart n'est pas concluant (Fisher exact, p = 0,41) et les essais répètent les mêmes objectifs. Ces chiffres mesurent une cohérence, pas l'exactitude pédagogique.

| Levier du plan | État |
|---|---|
| Réponse calculée par la sandbox | programmé (`reponse_calculee`), non activé : cohérence obtenue par construction |
| Modèle `qwen2.5:7b` | non comparé, téléchargement de 4,7 Go non effectué |
| Anti-recopie | en service, signale sans bloquer |
| Consigne finale | mesurée, non retenue |

## Outils de la campagne humaine

`evaluation/accuracy.py` (exactitude, borne de Clopper-Pearson, kappa) et `docs/PROTOCOLE_EVALUATION.md`, à faire relire par l'encadrant.

## Sécurité

| Contrôle | Résultat |
|---|---|
| Toutes les routes appelées sans session | 401, sauf santé et connexion |
| Requête d'une autre origine | refusée |
| Support contenant une consigne malveillante | ni statut ni rôle modifié à l'import |
| Sauvegarde SQLite à chaud | intégrité et nombre de lignes vérifiés |

Le test d'injection couvre l'import et les droits. Il ne mesure pas l'influence du texte piégé sur le contenu que rédige le modèle.

## Tests

- Preuve 174, conservée : 1321 réussis, **1 échec** (`test_fenetre_de_cinq_minutes`). Sa marge d'une seconde ne suffisait pas avec six conteneurs en parallèle ; il passait seul 3 fois sur 3. Marge portée à dix secondes.
- Preuve 175 : **1322 réussis**, aucun échec, en six parties parallèles (2 min 21 s pour la plus longue).
- Preuve 173 : export LaTeX compilé avec `pdflatex`. Avec `xelatex`, le caractère « œ » est perdu.

## Non fait

Exactitude, avis d'enseignants, comparaison avec des contenus humains, temps gagné, génération réelle sur les cinq domaines, import dans un vrai Moodle.
