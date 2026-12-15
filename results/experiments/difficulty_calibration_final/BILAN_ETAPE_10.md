# EduForge AI - Etape 10

## Calibration automatique de la difficulte

### Objectif

Estimer la difficulte des QCM et exercices
et identifier les ecarts avec le niveau demande.

### Methode

- Bloom : 30 %
- Raisonnement : 25 %
- Complexite technique : 20 %
- Prerequis : 15 %
- Autonomie : 10 %

### Classification

- Facile : score inferieur a 35
- Intermediaire : score de 35 a moins de 70
- Difficile : score superieur ou egal a 70

### Fonctionnalites

- Calcul pondere deterministe.
- Extraction automatique des facteurs.
- Comparaison du niveau demande et estime.
- Detection des ecarts.
- Recommandations pedagogiques.
- Rapports JSON structures.
- Aucun appel LLM supplementaire.
- Validation humaine requise.

### Resultats confirmes

- Tests du moteur : 33/33.
- Tests de l'estimateur : 11/11.
- Tests specifiques : 44/44.
- Suite globale : 833/833.
- Scenarios controles : 5.
- Contenus generes analyses : 5.
- Contenus conformes : 3.
- Ecarts signales : 2.
- Taux de concordance : 60.0 %.

### Limites

- Pondérations et seuils heuristiques.
- Regles lexicales non exhaustives.
- Dependance au niveau de Bloom declare.
- Absence de validation par des enseignants.
- Echantillon experimental de petite taille.
- Difficulte psychometrique non mesuree.
- Pas de recalibration automatique du contenu.
- Module non encore integre au workflow LangGraph.

### Conclusion

Le moteur fournit une estimation explicable
de la difficulte pedagogique et signale
les incoherences potentielles de classification.

Il constitue un outil d'aide a la validation
pedagogique, sans remplacer l'expertise humaine.
