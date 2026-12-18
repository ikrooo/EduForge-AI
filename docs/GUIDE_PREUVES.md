# EduForge AI — Guide des preuves scientifiques

## Objectif

Les preuves documentent les étapes du développement
et permettent de rédiger le rapport sans reproduire inutilement les expérimentations.

## Organisation

### captures/

Captures originales des étapes de développement,
des résultats, des tests et des diagrammes.

### results/report_logs/

Résultats terminaux détaillés au format TXT.

Conserver les preuves des réussites ainsi que les
échecs significatifs et leurs corrections.

### results/etape_13/ à results/etape_16/

Résultats terminaux des étapes 13 à 16, numérotés
à partir de 155.

### results/experiments/

Sauvegardes techniques et scientifiques par étape.

Consulter les fichiers BILAN_ETAPE_*.md et les
manifestes JSON pour retrouver les résultats,
les limitations et les fichiers associés.

Les bases SQLite binaires et fichiers temporaires
ne sont pas inclus dans le dépôt Git.

### results/diagrams/

Diagrammes des workflows et de l'architecture.

### results/dspy/

Résultats de l'optimisation DSPy, comparaisons
avant/après et modèle de prompting optimisé.

### results/*.json

Résultats structurés des générations, vérifications,
calibrations, variantes et de la banque SQLite.

## Utilisation dans le rapport

Ne pas insérer toutes les captures dans le rapport.

Sélectionner les preuves visuelles les plus pertinentes
pour le corps du rapport.

Placer les captures complémentaires dans les annexes.

Utiliser des tableaux synthétiques pour comparer
les résultats expérimentaux.

Pour les longues sorties terminal, privilégier
les listings LaTeX avec lstinputlisting.

Exemple :

\lstinputlisting[
    caption={Validation globale du socle technique},
    basicstyle=\ttfamily\scriptsize,
    breaklines=true
]{results/report_logs/152_tests_globaux_sqlite.txt}

## Résultats de référence

- 985 tests globaux réussis à la fin de l'étape 12.
- Fin de l'étape 12 : 107,78 secondes (preuve 152).
- Avant publication sur GitHub : 102,52 secondes (preuve 154).
- Environnement Docker commun : 75,31 secondes (preuve 155).
- Socle de l'API, 1016 tests : 101,59 secondes (preuve 156).
- Socle de l'API après relecture, 1037 tests :
  94,57 secondes (preuve 158).
- Comptes, sessions et rôles, 1080 tests :
  112,31 secondes (preuve 159).
- Import des supports, 1120 tests :
  136,11 secondes (preuve 160).
- Banque, vérification et validation, 1164 tests :
  167,38 secondes (preuve 161).
- Tâches longues et génération, 1195 tests avant relecture :
  199,82 secondes (preuve 162).
- Tâches longues après relecture, avant migration de la base :
  6 échecs sur 1201 (preuve 163, conservée).
- Tâches longues après relecture et migration, 1202 tests :
  199,47 secondes (preuve 164).
- Variantes et assistant, 1232 tests avant relecture :
  275,29 secondes (preuve 165).
- Variantes et assistant après relecture, 1235 tests :
  239,58 secondes (preuve 166).
- Interface React (route de l'avis du critique), 1236 tests :
  225,29 secondes (preuve 167).
- Parcours réel par l'API : 112,1 secondes (preuve 168).
- Exports, première exécution interrompue (preuve 169), puis
  1280 tests réussis (preuve 170).
- Campagne de 40 générations réelles (preuve 172).
- Compilation d'un export LaTeX (preuve 173).
- Suite complète, 1 échec dû à une marge de temps (preuve 174,
  conservée), puis 1322 tests réussis (preuve 175).
- Le numéro 171 n'a pas été attribué.
- Réponse de /api/health sur le serveur réel, Ollama
  démarré, le 16 décembre 2026 (preuve 157).
- 6 contenus originaux.
- 27 variantes candidates.
- 33 contenus pédagogiques enregistrés.
- 5 rapports de difficulté.
- Aucun contenu approuvé par un enseignant.

## Précautions scientifiques

Ne pas inventer de résultats.
Ne pas modifier les preuves historiques.
Distinguer simulations et expérimentations réelles.
Distinguer validation technique et validation pédagogique.
Ne pas confondre les 985 tests avec une exactitude de 95 %.

Certains numéros de preuves peuvent être manquants.
Ne pas fabriquer de preuves pour compléter la numérotation.
