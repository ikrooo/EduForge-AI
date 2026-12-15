# EduForge AI — Bilan de l'étape 7

## Vérification scientifique Python

Date : 14 décembre 2026

Statut : validation fonctionnelle réussie

## 1. Objectifs

- Vérifier automatiquement les programmes Python générés.
- Comparer les résultats calculés aux réponses attendues.
- Détecter les réponses incorrectes et les QCM ambigus.
- Exécuter les programmes dans un environnement isolé.
- Intégrer les preuves scientifiques à la boucle de correction.

## 2. Technologies utilisées

- Python 3.12
- AST
- Pydantic
- Bubblewrap
- prlimit
- LangGraph
- Pytest
- Graphviz

## 3. Protections implémentées

- Liste restrictive des constructions Python autorisées.
- Blocage des importations interdites.
- Restriction des accès aux fichiers.
- Isolation réseau.
- Isolation des processus.
- Limitation du temps CPU.
- Limitation de la mémoire.
- Limitation des sorties.
- Refus d'exécution sans backend d'isolation disponible.

## 4. Configuration de la sandbox

| Paramètre | Valeur |
|---|---|
| Temps maximal | 3 secondes |
| Temps CPU | 2 secondes |
| Mémoire | 128 Mo |
| Sortie maximale configurée | 4096 octets |
| Taille maximale du code | 10000 caractères |

## 5. Résultats expérimentaux

### Exercices pratiques

- Exercice original Qwen : résultat attendu 30, calculé 30.
- Réponse volontairement incorrecte : incohérence détectée.
- Programme volontairement incorrect : incohérence détectée.

### QCM

- QCM initial Qwen : programme absent.
- QCM Reflection Loop : variable note non initialisée.
- QCM LangGraph : programme absent.
- Référence corrigée manuellement : réponse B confirmée.
- Mauvaise réponse volontaire : détectée.

## 6. Intégration LangGraph

- 9 noeuds fonctionnels.
- 11 noeuds au total.
- 18 transitions.
- Rapport scientifique associé à chaque version du contenu.
- Transmission du feedback scientifique au correcteur.
- Invalidation des rapports après modification.
- Décision combinée critique et vérificateur scientifique.
- Validation humaine finale obligatoire.

## 7. Résultats des tests

| Indicateur | Résultat |
|---|---|
| Tests globaux | 283/283 |
| Durée des tests globaux | 15,86 secondes |
| Tests d'intégration LangGraph | 16/16 |
| Campagne complémentaire | 14/14 |
| Tests fonctionnels | 2/2 |
| Tests de sécurité | 6/6 |
| Tests des ressources | 3/3 |
| Tests de fiabilité | 3/3 |
| Durée campagne complémentaire | 2,45 secondes |

## 8. Limites

- La sécurité n'a pas fait l'objet d'une certification exhaustive.
- La comparaison des sorties ne garantit pas la validité
  pédagogique intégrale du programme.
- Certains contenus théoriques ne sont pas vérifiables par Python.
- La classification des QCM repose partiellement sur des heuristiques.
- Les derniers tests d'intégration utilisent des agents simulés
  et une véritable sandbox Python.
- La correction autonome par le LLM reste à évaluer.
- La validation finale par un enseignant reste obligatoire.

## 9. Conclusion

L'étape 7 permet de compléter les évaluations des agents
génératifs par des preuves d'exécution déterministes.

Le vérificateur peut détecter certaines incohérences malgré
une évaluation favorable du critique et déclencher une correction.

Prochaine étape : vérification mathématique avec SymPy.
