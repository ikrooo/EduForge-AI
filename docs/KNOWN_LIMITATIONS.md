# Limites connues et améliorations prioritaires

## Extraction documentaire

- PDF textuels et PPTX pris en charge.
- OCR des documents scannés non implémenté.
- Compréhension des figures et diagrammes non garantie.
- Préservation de l'indentation du code à améliorer.

## Génération et critique

- Les LLM peuvent produire des réponses incorrectes.
- Le critique peut accepter un contenu imparfait.
- Certaines questions restent en attente de révision.
- Détecter les programmes annoncés mais absents.
- Renforcer la détection des placeholders.
- Contrôler les formulations ambiguës et les doublons
  de réponses sur le plan sémantique.

## Vérification scientifique

- Le sandbox Python utilise Bubblewrap sous Linux.
- Aucun repli vers une exécution non isolée.
- La sécurité du sandbox n'est pas certifiée.
- SymPy traite un sous-ensemble contrôlé d'expressions.
- Le processus SymPy possède des limites de ressources,
  mais ne constitue pas une isolation réseau et fichiers.
- Les calculs physiques et les unités ne sont pas
  systématiquement vérifiés.
- Vérifier l'intention réelle des QCM contenant du code.
- Ne pas confondre cohérence d'une solution et
  exactitude pédagogique complète.

## Optimisation DSPy

- Dataset expérimental synthétique de petite taille.
- Pas de réentraînement des poids du LLM.
- Métrique stricte pouvant refuser des synonymes.
- Service optimisé indépendant du workflow principal.

## Calibration

- Pondérations et seuils heuristiques.
- Dépendance au niveau de Bloom déclaré.
- Estimation lexicale de la difficulté.
- Validation empirique auprès des étudiants absente.

## Variantes

- Équivalence sémantique non démontrée formellement.
- Équivalence psychométrique non mesurée.
- Risque de conserver les erreurs du contenu original.
- Certaines variantes numériques ont la même réponse.
- Modèles numériques prédéfinis.
- Validation humaine nécessaire.

## SQLite

- Authentification et autorisations à implémenter.
- Identité du validateur actuellement déclarative.
- Rapports scientifiques à intégrer.
- Identifier les documents par leur empreinte réelle.
- Empêcher la réutilisation de rapports obsolètes.
- Harmoniser le statut SQL avec les données affichées.
- Ne pas considérer les 33 contenus comme approuvés.

## Évaluation

- Les 985 tests ne prouvent pas une exactitude de 95 %.
- Cinq mots de passe faux en cinq minutes bloquent un compte
  pendant cinq minutes, même envoyés par un autre que son
  titulaire. L'API n'écoute que sur la machine locale, ce qui
  limite ce risque ; aucun déblocage par un administrateur.
- Une variante numérique ou une reformulation dont l'équivalence
  n'est pas démontrée n'a pas de rapport de vérification propre :
  son approbation est toujours forcée et tracée.
- Les vérifications ne sont pas limitées par utilisateur (deux à la
  fois pour tout le serveur, une seule par contenu).
- Aucun quota d'import : un utilisateur connecté peut remplir
  le volume des dépôts avec des fichiers distincts de 20 Mo.
- Les PDF numérisés (images sans texte) sont refusés :
  l'OCR n'est pas pris en charge.
- Une analyse de cours ne s'annule qu'entre deux étapes : celle
  d'un long support occupe la file jusqu'à sa fin.
- Relancer l'analyse d'un document remplace ses objectifs : une
  génération déjà en file vise alors l'objectif de même numéro.
- Le message d'échec d'un agent (texte de l'erreur, tronqué à
  300 caractères) est visible de l'auteur de la tâche.
- L'avis du critique enregistré n'est pas invalidé par une
  modification du contenu, contrairement au rapport scientifique.
- L'historique des tâches n'est jamais purgé.
- Les limites de calcul (deux variantes numériques à la fois) et
  d'assistant (une question à la fois) valent pour un processus :
  le serveur est lancé avec un seul processus uvicorn.
- Deux graines peuvent produire la même permutation d'un QCM : la
  seconde demande renvoie alors la variante existante.
- L'assistant pédagogique répond sans vérification : sa réponse
  doit être relue (« validation humaine requise »).
- La documentation interactive (/docs) reste accessible sans
  connexion : elle ne décrit que les routes, sans données.
- Les types TypeScript de l'interface (`frontend/src/api.ts`)
  sont écrits à la main d'après `backend/schemas.py`, pas
  générés depuis OpenAPI : un champ modifié côté serveur doit
  l'être aussi dans ce fichier.
- Analytics : aucune passation réelle ; les réponses simulées ne
  prouvent rien sur les questions.
- 2 exercices pratiques générés sur 20 sont cohérents avec le prompt
  actuel ; le contrôle statique refuse `type`, `try` et les méthodes.
- Le test d'injection couvre les statuts et les droits, pas
  l'influence du texte piégé sur la rédaction du modèle.
- Exports : l'import réel dans un Moodle n'a pas été testé. L'export
  LaTeX se compile avec `pdflatex` ; `xelatex` perd le « œ ».
- Exports DOCX : la formule est écrite en OMML sous forme linéaire
  (`x^2 - 9 = 0`), pas en équation structurée.
- Exports GIFT : le corrigé des questions ouvertes est omis, GIFT
  n'ayant pas d'équivalent du champ `graderinfo` de Moodle XML.
- Un export refuse toute la sélection si un seul élément n'est pas
  approuvé (sauf en mode brouillon) : il ne l'écarte pas en silence.
- L'interface est servie par le serveur de développement Vite ;
  aucune configuration de production (fichiers statiques servis
  par l'API ou un serveur web) n'est fournie.
- Le paquet JavaScript dépasse 500 ko (Recharts) : il n'est pas
  découpé par page.
- Le programme DSPy a été optimisé et mesuré avec
  `qwen2.5:3b`. Si `OLLAMA_MODEL` change, son score
  de test ne s'applique plus.
- L'évaluation humaine reste à réaliser.
- La comparaison IA/humains reste à réaliser.
- Le temps gagné reste à mesurer.
- Les supports synthétiques doivent être identifiés.
- Aucun résultat d'étudiant ne doit être inventé.

## Priorités d'intégration

1. Backend fonctionnel et sécurisé.
2. Connexion des modules existants.
3. Interface graphique.
4. Exports obligatoires.
5. Analyse psychométrique.
6. Évaluation scientifique finale.
7. Documentation et soutenance.
