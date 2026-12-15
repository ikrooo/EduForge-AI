# Instructions de développement — EduForge AI

## Mission

Finaliser EduForge AI sans reconstruire les douze
étapes techniques déjà réalisées.

## Documentation obligatoire

Avant toute modification, consulter :

- HANDOVER.md
- PROJECT_STATUS.md
- docs/CONSIGNES_PROJET.md
- docs/KNOWN_LIMITATIONS.md
- docs/PROMPT_CODEX.md

## Préservation du projet

- Préserver les 985 tests existants.
- Ne jamais supprimer un test pour masquer un échec.
- Ne pas modifier les résultats expérimentaux historiques.
- Ne pas supprimer les preuves et sauvegardes.
- Préserver les interfaces publiques des modules.
- Justifier les modifications du code existant.
- Utiliser des bases SQLite temporaires dans les tests.
- Ne pas approuver artificiellement les contenus réels.

## Architecture cible

Frontend : React, TypeScript, Vite, Tailwind CSS,
Lucide React et Recharts.

Backend : FastAPI, Pydantic et services Python existants.

Réutiliser agents/, workflows/, tools/, optimization/
et database/.

## Sécurité

- Ne jamais lire ou afficher des secrets sans nécessité.
- Ne pas inclure .env dans Git.
- Utiliser des variables d'environnement.
- Restreindre les accès aux fichiers importés.
- Valider les chemins, formats et tailles des fichiers.
- Utiliser des requêtes SQL paramétrées.
- Vérifier les autorisations côté serveur.
- Restreindre les origines CORS.
- Limiter les ressources et les traitements concurrents.
- Ne jamais contourner Bubblewrap.
- Ne pas utiliser eval ou exec sur des entrées utilisateur.
- Ne jamais exposer les corrections aux étudiants.

## Qualité scientifique

- Ne pas inventer de résultats.
- Distinguer les tests simulés des expériences réelles.
- Distinguer vérification automatique et validation humaine.
- Ne pas présenter les scores DSPy comme exactitude globale.
- Documenter les limitations.
- Préserver la provenance pédagogique.

## Méthode de travail

1. Inspecter le code existant.
2. Identifier les composants réutilisables.
3. Proposer un plan court.
4. Implémenter une fonctionnalité cohérente.
5. Compiler et exécuter les tests ciblés.
6. Corriger les régressions.
7. Documenter les changements.

## Commande de référence

python -m pytest tests/ -q --tb=short

Le dernier résultat confirmé est de 985 tests réussis.

Ne pas déclarer de nouveaux résultats sans exécution réelle.

## Interface graphique

- Langue française.
- Style SaaS EdTech professionnel.
- Orange principal : #F97316.
- Orange foncé : #EA580C.
- Bleu nuit : #0F172A.
- Crème : #FFF7ED.
- Blanc cassé : #FAFAF9.
- Vert validation : #16A34A.
- Rouge erreur : #DC2626.

Afficher des données réelles issues du backend.

Signaler explicitement toute fonctionnalité indisponible.
