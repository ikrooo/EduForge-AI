# Mission Codex — Finaliser EduForge AI

Agis comme un ingénieur senior en IA agentique,
développement full-stack, cybersécurité et pédagogie.

Lis intégralement AGENTS.md, HANDOVER.md,
PROJECT_STATUS.md, CONSIGNES_PROJET.md
et KNOWN_LIMITATIONS.md avant de modifier le projet.

Le socle technique existe déjà.
Douze étapes sur dix-huit sont terminées.
La suite globale comprend 985 tests réussis.

Ne reconstruis pas le projet.

## Mission 1 — Audit et intégration backend

- Inspecter les modules et leurs interfaces réelles.
- Vérifier les dépendances et la configuration Ollama.
- Construire une API FastAPI documentée.
- Connecter les agents et LangGraph.
- Connecter les services de vérification scientifique.
- Connecter DSPy, calibration et variantes.
- Exploiter la banque SQLite existante.
- Enregistrer les rapports scientifiques avec provenance
  et identification de la version exacte du contenu.
- Prévoir le suivi des générations longues.
- Implémenter les contrôles d'accès et validations.
- Écrire les tests API et les tests d'intégration.

## Mission 2 — Interface React

Utiliser React, TypeScript, Vite, Tailwind CSS,
Lucide React et Recharts.

Créer huit pages :

1. Tableau de bord.
2. Analyse des cours PDF et PPTX.
3. Studio de génération.
4. Centre de vérification.
5. Variantes anti-triche.
6. Banque de questions.
7. Exports pédagogiques.
8. Analytics.

Fonctionnalités :

- Importation des supports.
- Extraction et visualisation des objectifs Bloom.
- Génération de QCM, exercices et fiches.
- Historique des étapes du workflow.
- Affichage des résultats critiques et scientifiques.
- Calibration de difficulté.
- Création de variantes.
- Recherche et filtres.
- Validation humaine et historique.
- Export des contenus approuvés.
- Statistiques et graphiques réels.

Design SaaS EdTech académique et professionnel.

Palette :

- Orange #F97316.
- Orange foncé #EA580C.
- Bleu nuit #0F172A.
- Crème #FFF7ED.
- Blanc cassé #FAFAF9.
- Blanc #FFFFFF.
- Gris #64748B.

Interface responsive, entièrement en français,
avec états de chargement, erreurs, confirmations,
navigation latérale et graphiques lisibles.

Ne pas remplacer les fonctionnalités réelles par
des données fictives ou des mocks de démonstration.

## Mission 3 — Exports pédagogiques

Implémenter les quatre formats obligatoires :

- Moodle XML.
- GIFT.
- DOCX.
- LaTeX.

Préserver les accents, formules et blocs de code.
Échapper les caractères spéciaux.

Proposer les versions étudiant et enseignant
lorsque le format le permet.

Les exports présentés comme validés doivent
contenir uniquement des contenus approuvés.

Tester la structure des fichiers et effectuer,
si possible, une importation réelle dans Moodle.

## Mission 4 — Analyse psychométrique

Importer les résultats anonymisés depuis CSV.

Calculer :

- Indice de difficulté p = bonnes réponses /
  nombre de réponses valides.
- Indice de discrimination D = taux de réussite
  du groupe supérieur - taux du groupe inférieur.
- Corrélation point-bisériale corrigée, si possible.

Définir et documenter les règles de constitution
des groupes supérieur et inférieur.

Gérer les valeurs manquantes, scores constants,
petits échantillons et indices non calculables.

Afficher les indicateurs et graphiques.
Comparer difficulté estimée et difficulté observée.

En absence de données réelles, utiliser exclusivement
des données synthétiques clairement identifiées.

## Mission 5 — Évaluation finale

Évaluer sur cinq domaines :

- Python.
- Mathématiques.
- Cybersécurité.
- Génie électrique.
- Management.

Mesurer :

- Exactitude scientifique.
- Pertinence pédagogique.
- Alignement sur les sources.
- Respect de Bloom.
- Couverture des notions.
- Difficulté.
- Temps de génération.
- Temps de correction humaine.
- Temps gagné.

Comparer les contenus avant et après vérification.
Comparer les contenus IA aux contenus humains.

Préparer une grille de validation pour les enseignants.

L'objectif officiel d'exactitude est >= 95 %.
Cet objectif doit être mesuré, jamais fabriqué.

Documenter le dénominateur, les contenus incorrects,
rejetés et non vérifiables.

## Mission 6 — Optimisation et sécurité

Traiter les limites recensées dans KNOWN_LIMITATIONS.md.

Prioriser les corrections réellement nécessaires.

Vérifier notamment :

- Importation de fichiers non fiables.
- Limites de taille.
- Traversée de chemins.
- Authentification et autorisations.
- CORS.
- Confidentialité des corrections.
- Délais Ollama.
- Concurrence des traitements.
- Isolation du code généré.
- Cohérence et fraîcheur des rapports scientifiques.
- Intégrité SQLite.

Ne pas prétendre que le système est certifié sécurisé.

## Mission 7 — Livrables académiques

Préparer :

- Rapport scientifique complet.
- Documentation utilisateur.
- Documentation d'installation.
- Présentation de soutenance de 10 minutes.
- Scénario de démonstration.
- Bilan technique final.

Réutiliser les preuves existantes.

Les sorties terminal longues doivent être intégrées
comme listings LaTeX ou tableaux, plutôt que comme
captures illisibles.

## Critères de finalisation

- Application fonctionnelle de bout en bout.
- Modules existants préservés.
- Tests de non-régression réussis.
- Exports réellement générés.
- Analyse psychométrique fonctionnelle.
- Banque de questions exploitable.
- Résultats scientifiques honnêtes.
- Documentation reproductible.

Commencer uniquement par l'audit du dépôt et le plan
d'intégration. Ne pas lancer toutes les missions
simultanément.
