# Bilan de l'étape 13 : backend FastAPI et interface React

Date : 18 décembre 2026.

## Ce qui a été livré

| Lot | Contenu | Pull request |
|---|---|---|
| 13.0 | Environnement Docker commun, plan des étapes 13 à 18 | #1 (fusionnée) |
| 13.1 | Socle de l'API : santé, erreurs, limites de taille, origine | #2 |
| 13.2 | Comptes, rôles, sessions, limitation des tentatives | #3 |
| 13.3 | Import des supports (PDF, PPTX), droits confirmés | #4 |
| 13.4 | Banque, vérification scientifique, validation enseignante | #5 |
| 13.5 | Tâches longues (analyse, génération), file entre processus | #6 |
| 13.6 | Variantes (permutations, reformulations, numériques), assistant | #7 |
| 13.7 | Interface React branchée sur l'API | #8 |
| 13.8 | Parcours réel et présent bilan | branche `feature/13-8-bilan` |

Les lots 13.1 à 13.6, qui touchent à la sécurité et aux données, ont chacun été relus par un agent indépendant. Les constats critiques et importants ont été corrigés, chacun avec un test vu en échec avant la correction. Les constats mineurs sont listés dans `docs/KNOWN_LIMITATIONS.md`.

## Tests

| Preuve | Suite | Résultat |
|---|---|---|
| 155 | socle, environnement Docker commun | 985 réussis, 75,31 s |
| 164 | API jusqu'aux tâches longues | 1202 réussis, 199,47 s |
| 166 | API jusqu'aux variantes | 1235 réussis, 239,58 s |
| 167 | API et route de l'interface | **1236 réussis, 225,29 s** |

Les 985 tests d'origine passent toujours ; aucun n'a été supprimé. L'interface a ses propres tests : 8 réussis (Vitest).

## Parcours réel (preuve 168)

`evaluation/parcours_reel.py` lancé le 18 décembre 2026 contre une API Docker séparée, sur une base neuve (volume supprimé ensuite), avec deux comptes de test (`test-auteur`, `test-enseignant`). Support : `data/courses/cours_reel.pdf`. Modèle : `qwen2.5:3b` par Ollama. Durée totale : 112,1 s.

| Étape | Observé |
|---|---|
| Import | `DOC-312eef169de5124f`, droits confirmés |
| Analyse | 8 objectifs extraits en 12 s |
| Génération, objectif 0 (variables) | 3 itérations, score du critique 73,0 puis 80,5 puis 100,0 ; fin `accepted_pending_verification` |
| Génération, objectif 1 (conditions) | 3 itérations à 74,5 ; vérification Python `requires_human_review` (erreur d'exécution) |
| Vérification par l'API | `not_applicable` pour le premier QCM, `requires_human_review` pour le second |
| Droits | approbation refusée au compte auteur (403) |
| Rejet par l'enseignant | premier QCM, statut `rejected` |
| Approbation par l'enseignant | second QCM : **refusée** par la règle `validation_forcee_requise`, la vérification n'ayant pas conclu. Le statut reste `pending_review`. |

Le parcours ne contient donc **aucune approbation** : la seule approbation possible aurait exigé de forcer, ce qui n'a pas été fait pour un compte de test. Le garde-fou se comporte comme prévu. Une approbation réelle reste à faire par un enseignant, sur un contenu qu'il a relu.

Le parcours a été conduit par l'API (HTTP), pas par l'interface. L'interface a été vérifiée séparément, sur une autre base de démonstration : connexion, tableau de bord, banque, fiche d'un QCM, variantes, à 1440, 768 et 390 px.

## Écarts au plan

- Types TypeScript écrits à la main au lieu d'être générés par `openapi-typescript`.
- Le contrat OpenAPI n'a pas été figé dans un fichier versionné ; il reste servi par `/openapi.json`.
- Navigation au clavier : lien d'évitement et focus visible présents, mais aucun parcours complet au clavier n'a été conduit.

## Reste à faire par le groupe

- Relire les pull requests #2 à #8 (un autre membre que l'auteur) et les fusionner dans l'ordre.
- Faire approuver ou rejeter de vrais contenus par un enseignant.
- Les tâches humaines listées dans `docs/PLAN_ETAPES_13_18.md` (enseignants évaluateurs, supports autorisés, passation étudiante).
