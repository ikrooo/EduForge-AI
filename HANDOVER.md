# EduForge AI — Transmission du projet

## Contexte académique

- Établissement : ENSA Béni Mellal — USMS
- Filière : Intelligence Artificielle et Cybersécurité
- Module : IA Générative et IA Agentique
- Encadrant : Pr. Youssef SAADI
- Année universitaire : 2026-2027
- Sujet : Projet 10 — Générateur agentique de contenus
  pédagogiques et d'évaluations alignés sur les référentiels.

## Objectif

Développer un outil auteur intelligent permettant de
générer, vérifier, améliorer, organiser et exporter
des contenus pédagogiques à partir de supports de cours.

## Avancement

Développement des 18 étapes livré ; mesures humaines à réaliser
(voir `docs/PROTOCOLE_EVALUATION.md`).

Dernière suite globale exécutée :
1322 tests réussis le 18 décembre 2026, dans l'environnement
Docker commun (preuve 175) : les 985 du socle et 337 pour l'API,
les exports, la psychométrie et l'évaluation.
L'interface React (lot 13.7) a ses propres tests :
11 réussis avec `npm test` dans `frontend/`.

Suites précédentes, 985 tests :

- fin de l'étape 12, machine initiale : 107,78 secondes (preuve 152) ;
- avant publication sur GitHub, machine initiale : 102,52 secondes (preuve 154) ;
- environnement Docker commun : 75,31 secondes (preuve 155).

Première version de l'API, 1016 tests : 101,59 secondes
(preuve 156) ; après relecture, 1037 tests : 94,57 secondes
(preuve 158).

## Travail déjà réalisé

1. Configuration de l'environnement.
2. Extraction documentaire PDF et PPTX.
3. Agent analyste du cours.
4. Agent générateur de QCM, exercices et fiches.
5. Agent critique, solveur et correcteur.
6. Orchestration LangGraph et Reflection Loop.
7. Sandbox Python avec Bubblewrap.
8. Vérification mathématique avec SymPy.
9. Optimisation DSPy.
10. Calibration de la difficulté.
11. Variantes anti-triche.
12. Banque de questions SQLite.
13. Backend FastAPI et interface React.
14. Exports Moodle XML, GIFT, DOCX et LaTeX.
15. Analyse psychométrique.
16. Outils d'évaluation et contrôles de sécurité.
17. Rapport scientifique (`rapport/`).
18. Diaporama de soutenance (`presentation/`).

## Travail restant

1. Campagne d'évaluation avec des enseignants (étape 16).
2. Comparaison avec des contenus humains et temps gagné.
3. Passation auprès d'étudiants.
4. Import d'un export dans un vrai Moodle.
5. Relecture du rapport par les trois membres, nom du troisième
   membre sur la couverture du rapport et du diaporama.
6. Trois répétitions chronométrées et vidéo de secours.

## Organisation technique

- agents/ : agents intelligents et schémas Pydantic.
- workflows/ : orchestration LangGraph.
- tools/ : extraction, vérification, difficulté et variantes.
- optimization/ : DSPy, métriques et service optimisé.
- prompts/ : instructions des agents.
- database/ : persistance et gestion pédagogique.
- data/ : supports de test, dataset DSPy et base SQLite.
- tests/ : tests automatisés et scripts expérimentaux.
- results/ : résultats, preuves et sauvegardes.
- captures/ : preuves visuelles.
- docs/ : documentation de reprise.
- evaluation/ : psychométrie, exactitude, campagne de génération.
- exports/ : modèle commun et quatre formats d'export.
- backend/ et frontend/ : API FastAPI et interface React.
- rapport/ et presentation/ : livrables de soutenance.

## Documents à consulter avant développement

1. README.md
2. PROJECT_STATUS.md
3. AGENTS.md
4. docs/CONSIGNES_PROJET.md
5. docs/KNOWN_LIMITATIONS.md
6. docs/PROMPT_CODEX.md
7. results/experiments/*/BILAN_ETAPE_*.md

## Règles de collaboration

- Ne pas reconstruire les modules existants.
- Préserver les résultats expérimentaux historiques.
- Travailler sur une branche Git dédiée.
- Exécuter les tests avant chaque intégration importante.
- Documenter les modifications.
- Ne jamais publier de secrets ou de configuration personnelle.
- Ne pas inventer de résultats scientifiques.
- Maintenir une validation humaine finale.
