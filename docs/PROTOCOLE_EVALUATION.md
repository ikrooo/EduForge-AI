# Protocole d'évaluation (étape 16)

Statut au 18 décembre 2026 : **protocole et outils prêts, campagne humaine non réalisée.**
Aucun chiffre d'exactitude, d'avis d'enseignant ou de temps gagné n'existe à ce jour.
Le protocole doit être relu par l'encadrant avant la campagne.

## 1. Échantillon

- 100 contenus **retenus** après vérification, 20 par domaine : Python, mathématiques, cybersécurité, génie électrique, management.
- Les objectifs sont choisis et écrits **avant** la génération.
- Le modèle, les prompts et le commit sont notés, puis gelés pendant toute la campagne.
- Tout contenu généré est compté, y compris les rejetés.

## 2. Grille par contenu

| Critère | Valeurs |
|---|---|
| Exactitude | correct, incorrect, non vérifiable |
| Pertinence, alignement sur la source, niveau de Bloom, clarté, difficulté | note de 1 à 5 |

Un contenu est **incorrect** si la réponse annoncée est fausse, si deux propositions sont justes ou si l'énoncé est insuffisant pour répondre.

Deux évaluateurs indépendants notent au moins 30 contenus en commun. Leur accord est mesuré par le kappa de Cohen (`evaluation/accuracy.py`, `cohen_kappa`). Les désaccords sont tranchés après le calcul, jamais avant.

## 3. Indicateur officiel

> exactitude = corrects / (corrects + incorrects + non vérifiables), parmi les contenus retenus

Il est toujours publié avec le nombre généré, le nombre rejeté et la borne inférieure à 95 % (Clopper-Pearson unilatérale) : `accuracy_report(notes)`.

| Corrects sur 100 | Borne inférieure | Formulation autorisée |
|---|---|---|
| 100 | 97,0 % | démontré au niveau de confiance de 95 % |
| 99 | 95,3 % | démontré au niveau de confiance de 95 % |
| 97 | 92,4 % | atteint sur l'échantillon |
| 95 | 89,8 % | atteint sur l'échantillon |
| moins de 95 | | non atteint, publié tel quel |

## 4. Trois mesures complémentaires

| Question | Méthode |
|---|---|
| La vérification améliore-t-elle l'exactitude ? | mêmes contenus notés en version initiale et en version finale |
| Les contenus valent-ils ceux d'un enseignant ? | 10 questions humaines et 10 générées par domaine, mélangées, origine masquée, même grille |
| Quel temps est gagné ? | rédaction manuelle contre relecture et correction, chronométrées chez les mêmes enseignants ; temps machine à part |

## 5. Passation auprès d'étudiants

- Réponses pseudonymes seulement, au format `participant;item;reponse` ; un fichier avec un nom, un e-mail ou un CNE est refusé par l'outil.
- Au moins 30 participants pour lire les indicateurs, 10 pour calculer la discrimination.

## 6. Ce qui ne compte pas comme une preuve d'exactitude

- le nombre de tests logiciels réussis ;
- la note donnée par l'agent critique ;
- la cohérence entre un programme et la réponse annoncée (elle ne dit pas que le programme répond à l'énoncé) ;
- les réponses simulées par le modèle de Rasch.
