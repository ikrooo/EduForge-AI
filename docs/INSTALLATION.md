# Installation et reprise — EduForge AI

## Prérequis

- Linux Ubuntu ou WSL2 sous Windows.
- Python 3.12.
- Git.
- Ollama.
- Bubblewrap.
- Node.js et npm pour le futur frontend.

## 1. Cloner le dépôt

Cloner le dépôt GitHub privé après acceptation
de l'invitation du propriétaire.

Se placer à la racine du projet.

## 2. Installer les dépendances système

sudo apt update
sudo apt install -y python3-venv bubblewrap util-linux graphviz

## 3. Créer un environnement Python

python3 -m venv ~/venvs/eduforge

source ~/venvs/eduforge/bin/activate

python -m pip install --upgrade pip

python -m pip install -r requirements-lock.txt

Si le fichier verrouillé contient des dépendances
incompatibles avec la nouvelle machine, examiner
les erreurs avant d'utiliser requirements.txt.

## 4. Configurer Ollama

Installer Ollama puis télécharger les modèles :

ollama pull qwen2.5:3b
ollama pull llama3.2:3b

Démarrer Ollama si nécessaire :

ollama serve

Créer la configuration locale :

cp .env.example .env

Adapter OLLAMA_BASE_URL si Ollama fonctionne
sur Windows et Python dans WSL.

Ne jamais publier le fichier .env.

## 5. Vérifier la connexion

curl http://127.0.0.1:11434/api/tags

Adapter cette adresse à OLLAMA_BASE_URL.

## 6. Initialiser la banque SQLite

Depuis la racine du projet :

python -c "from database.repository import QuestionBank; from database.importer import import_existing_results; print(import_existing_results(QuestionBank()))"

La banque est reconstruite depuis les résultats JSON.

Résultat de référence :

- 6 contenus originaux.
- 27 variantes candidates.
- 5 rapports de difficulté.
- 0 contenu approuvé.

## 7. Vérifier les tests

python -m pytest tests/ -q --tb=short

Dernier résultat confirmé sur la machine initiale :
985 tests réussis.

Ce résultat doit être reproduit sur la nouvelle machine.

Les tests de sandbox nécessitent un environnement
Linux compatible avec Bubblewrap.

## 8. Reprendre le développement

Consulter :

- HANDOVER.md
- PROJECT_STATUS.md
- AGENTS.md
- docs/CONSIGNES_PROJET.md
- docs/KNOWN_LIMITATIONS.md
- docs/PROMPT_CODEX.md

Créer une branche dédiée aux développements restants.

Ne pas reconstruire les agents ou la banque SQLite.

L'interface React et FastAPI reste à développer.

## 9. Preuves scientifiques

Les résultats JSON nécessaires au fonctionnement
et aux tests sont conservés dans le dépôt.

Les captures et preuves terminales historiques
sont conservées séparément par la propriétaire
du projet et pourront être partagées après contrôle.
