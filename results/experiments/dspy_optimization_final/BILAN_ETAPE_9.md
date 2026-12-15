# EduForge AI - Etape 9

## Optimisation pedagogique avec DSPy

### Objectif

Ameliorer les reponses pedagogiques du modele local
Qwen 2.5 3B par optimisation few-shot, sans modifier
les poids du modele.

### Environnement

- Python 3.12.3
- DSPy 3.5.0
- Ollama
- Moteur DSPy lm15
- Qwen 2.5 3B
- Aucune installation supplementaire

### Dataset

- 50 exemples synthetiques
- 5 domaines pedagogiques
- Entrainement : 30 exemples
- Validation : 10 exemples
- Test reserve : 10 exemples
- Separation stratifiee
- Graine aleatoire : 42
- Aucun chevauchement des identifiants

### Baseline

| Strategie | Exactitude | Duree |
|---|---:|---:|
| Predict | 70.0 % | 52.81 s |
| ChainOfThought | 30.0 % | 78.74 s |

### Optimisation

- Optimiseur : BootstrapFewShot
- Strategie : Predict
- Demonstrations retenues : 4
- Tentatives de bootstrap : 4
- Duree : 33.33 s
- Aucun reentrainement des poids

### Resultats avant et apres optimisation

| Ensemble | Avant | Apres | Gain |
|---|---:|---:|---:|
| Validation | 70.0 % | 90.0 % | +20.0 points |
| Test | 50.0 % | 90.0 % | +40.0 points |

### Durees sur le test reserve

- Avant : 46.17 s
- Apres : 39.46 s

### Service pedagogique reutilisable

- Chargement du programme optimise
- Prise en charge de cinq domaines
- Controle des entrees et sorties
- Detection des placeholders non remplaces
- Validation humaine obligatoire

### Validation reelle du service

- Scenarios : 5
- Reponses correctes : 4
- Exactitude : 80.0 %
- Erreurs techniques : 0
- Duree totale : 27.77 s

### Tests automatises

- Dataset : 23/23
- Signatures et programmes : 17/17
- Metriques : 42/42
- Evaluateur : 8/8
- Service : 24/24
- Nouveaux tests : 114
- Suite globale : 789/789

### Limites scientifiques

- Corpus synthetique de petite taille.
- Metrique automatique stricte.
- Certains synonymes corrects sont rejetes.
- Risque d'erreurs de calcul et de terminologie.
- Placeholder observe lors du test final.
- Le service ne garantit pas l'exactitude des reponses.
- Absence de validation independante par des enseignants.
- Resultats non generalisables a tous les agents.
- Service non encore connecte au workflow LangGraph
  ni au backend FastAPI.
- Objectif global de 95 % non encore demontre.

### Conclusion

L'optimisation DSPy a ameliore l'exactitude mesuree
sur les ensembles de validation et de test reserves.

Le programme optimise est sauvegarde et reutilisable.
Les resultats experimentaux originaux sont conserves
sans modification de la metrique ni reoptimisation
sur l'ensemble de test.
