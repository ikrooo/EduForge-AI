# EduForge AI — État du projet

## Avancement au 18 décembre 2026

Développement des 18 étapes livré. Les mesures avec des personnes
(enseignants, étudiants) et les répétitions restent à faire.

| Étape | Fonctionnalité | État |
|---|---|---|
| 1 | Environnement | Terminé |
| 2 | Extraction documentaire | Terminé |
| 3 | Agent analyste | Terminé |
| 4 | Agent générateur | Terminé |
| 5 | Critique et Reflection Loop | Terminé |
| 6 | LangGraph | Terminé |
| 7 | Sandbox Python | Terminé |
| 8 | SymPy | Terminé |
| 9 | DSPy | Terminé |
| 10 | Calibration | Terminé |
| 11 | Variantes | Terminé |
| 12 | SQLite | Terminé |
| 13 | React et FastAPI | Terminé |
| 14 | Exports pédagogiques | Code terminé ; import Moodle réel non testé |
| 15 | Psychométrie | Code terminé ; aucune passation réelle |
| 16 | Évaluation et intégration finale | Outils et sécurité terminés ; campagne humaine à réaliser |
| 17 | Rapport | Rédigé (`rapport/rapport.pdf`), à relire par le groupe |
| 18 | Présentation | Diaporama prêt (`presentation/`), répétitions à faire |

## Résultats techniques confirmés

- Tests automatisés : 1322/1322, dont les 985 du socle (preuve 175) ; interface : 11/11 (Vitest).
- Exercices générés cohérents : 2 sur 20 avec le prompt actuel (preuve 172).
- Durée à la fin de l'étape 12 : 107,78 s (preuve 152).
- Durée avant publication sur GitHub : 102,52 s (preuve 154).
- Durée dans l'environnement Docker commun : 75,31 s (preuve 155).
- Durée avec le socle de l'API : 94,57 s (preuve 158).
- Durée avec les comptes et sessions : 112,31 s (preuve 159).
- Durée avec l'import des supports : 136,11 s (preuve 160).
- Durée avec la banque et la validation : 167,38 s (preuve 161).
- Durée avec les tâches longues et la génération : 199,47 s (preuve 164).
- Durée avec les variantes et l'assistant : 239,58 s (preuve 166).
- Durée avec la route de l'interface : 225,29 s (preuve 167).
- Contenus originaux : 6.
- QCM originaux : 3.
- Exercices originaux : 2.
- Fiche de révision : 1.
- Variantes QCM : 9.
- Variantes numériques : 15.
- Variantes sémantiques auditées : 3.
- Total des variantes : 27.
- Total des contenus candidats : 33.
- Contenus approuvés par des enseignants : 0.

## Banque SQLite

- Documents : 1.
- Contenus : 6.
- Variantes : 27.
- Rapports de difficulté : 5.
- Rapports scientifiques enregistrés : 0.
- Historique de validation : 0.
- Six tables relationnelles.
- Sauvegarde et restauration vérifiées.

## Optimisation DSPy

Dataset synthétique de 50 exemples dans cinq domaines.

- Entraînement : 30 exemples.
- Validation : 10 exemples.
- Test indépendant : 10 exemples.
- Validation avant optimisation : 70 %.
- Validation après optimisation : 90 %.
- Test avant optimisation : 50 %.
- Test après optimisation : 90 %.

Ces scores concernent une tâche de questions-réponses
avec une métrique stricte, et non l'ensemble du système.

## Calibration de la difficulté

- Bloom : 30 %.
- Raisonnement : 25 %.
- Complexité technique : 20 %.
- Prérequis : 15 %.
- Autonomie : 10 %.
- Cinq contenus examinés.
- Trois concordances et deux écarts signalés.

Il s'agit d'une estimation heuristique et non d'une
mesure psychométrique réalisée auprès des étudiants.

## Variantes sémantiques

- Tentatives : 5.
- Variantes initialement retenues : 4.
- Variantes retenues après audit : 3.
- Variantes rejetées : 2.
- Durée de génération : 46,61 secondes.

## Critères scientifiques restant à démontrer

- Exactitude des questions après vérification >= 95 %.
- Comparaison avec des contenus humains.
- Validation par des enseignants.
- Mesure du temps gagné.
- Analyse psychométrique après passation.
- Généralisation à plusieurs domaines.
