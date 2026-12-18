# Bilan de l'étape 15 : analyse psychométrique

Date : 18 décembre 2026. Statut : **code livré et testé ; aucune passation réelle.**

## Livré

- `evaluation/responses.py` : lecture d'un CSV `participant;item;reponse`, doublons et lignes incomplètes signalés, fichier refusé s'il contient un nom, un prénom, un e-mail ou un CNE.
- `evaluation/psychometrics.py` : difficulté p, discrimination D (groupes de 27 %), point-bisérial corrigé, Spearman. Un indicateur incalculable vaut `None`, jamais 0.
- `evaluation/synthetic.py` : réponses simulées (modèle de Rasch, graine fixe).
- `POST` et `GET /api/analytics/sessions`, `POST /api/analytics/demonstration`, réservés aux enseignants. Pseudonymes hachés avec un sel non conservé.
- Page Analytics : nuage p/D, distribution, tableau, comparaison avec la difficulté estimée, bandeau « Données synthétiques » non masquable.

## Vérifications

- 26 tests backend propres à l'étape ; interface 11/11 (Vitest) ; suite complète : preuve 175.
- Page ouverte dans un navigateur à 1440, 768 et 390 px : aucun débordement, aucune erreur JavaScript. Captures dans `captures/`, prises sur une base de démonstration séparée.

## Limites

- Les captures montrent des réponses **simulées**. La corrélation affichée (-0,32 sur 4 questions) n'a aucune valeur scientifique.
- À score égal, l'appartenance aux groupes extrêmes est départagée par le pseudonyme.
- Une question ouverte n'est pas corrigée automatiquement : ses réponses sont rejetées et signalées.
- Le sel n'étant pas conservé, deux imports ne peuvent pas être reliés.
