# Installation et reprise — EduForge AI

Deux méthodes : Docker (recommandée, identique pour les
trois membres du groupe) ou installation manuelle.

## 1. Cloner le dépôt

Cloner le dépôt GitHub. L'accès en écriture demande
une invitation de la propriétaire du projet.

Sous Windows, un clone antérieur à l'ajout de
`.gitattributes` contient des fins de ligne CRLF :
refaire un clone.

Se placer à la racine du projet.

## Installation avec Docker (recommandée)

Prérequis : Git, Docker avec Compose, et Ollama
installé sur la machine (pas dans le conteneur).

Télécharger les modèles :

```bash
ollama pull qwen2.5:3b
ollama pull llama3.2:3b
```

Sous Linux, lire d'abord « Particularités de Linux ».

Construire l'image, puis lancer les tests :

```bash
docker compose build backend
docker compose run --rm backend python -m pytest tests/ -q
```

Résultat attendu : 1235 tests réussis (les 985 du socle
et 179 pour l'API).

Initialiser la banque SQLite :

```bash
docker compose run --rm backend python -c "from database.repository import QuestionBank; from database.importer import import_existing_results; print(import_existing_results(QuestionBank()))"
```

Démarrer l'API :

```bash
docker compose up backend
```

Vérifier son état sur <http://localhost:8010/api/health> :

- `ollama` : Ollama répond ;
- `modeles_manquants` : modèles à télécharger avec `ollama pull` ;
- `sandbox` : Bubblewrap exécute réellement du code isolé.

La documentation interactive est sur <http://localhost:8010/docs>.

Utiliser `localhost`, pas 127.0.0.1 : le navigateur les
traite comme deux sites différents, et la session
ne serait pas transmise depuis le frontend.

Après une modification du code, relancer l'API avec
`docker compose restart backend`.

Aucun compte n'existe par défaut. En créer un ; le mot
de passe, d'au moins 12 caractères, est demandé au clavier :

```bash
docker compose run --rm backend python -m backend.create_user prof --role enseignant --nom "Mme Prof"
```

Rôles : `auteur` (importe et génère), `enseignant`
(valide les contenus) et `admin`.

La banque et les fichiers importés sont conservés dans
deux volumes Docker. `docker compose down` les garde ;
`docker compose down -v` les efface.

Réglages facultatifs dans `.env` :

- `EDUFORGE_PORT` : port local de l'API (8010 par défaut).
- `OLLAMA_URL_DOCKER` : adresse d'Ollama vue du conteneur.
- `EDUFORGE_FRONTEND_ORIGIN` : adresse du frontend autorisée
  à appeler l'API (`http://localhost:5173` par défaut).

Vérifié sous Windows avec Docker Desktop. macOS et Linux
n'ont pas encore été testés par le groupe.

### Interface React

L'interface tourne hors de Docker. Elle demande Node.js 22
ou plus récent. Depuis le dossier `frontend/` :

```bash
npm install
npm run dev
```

Ouvrir ensuite http://localhost:5173. Le serveur de
développement relaie `/api` vers l'API (port 8010 par
défaut) : navigateur et API partagent ainsi la même
origine. Pour une API sur un autre port :
`EDUFORGE_API=http://127.0.0.1:8011 npm run dev`.

Autres commandes :

- `npm test` : tests de l'interface (Vitest).
- `npm run typecheck` : vérification des types.
- `npm run build` : version de production dans `frontend/dist/`.

### Particularités de Linux

1. Ubuntu 23.10 et suivants bloquent les espaces de noms
dont Bubblewrap a besoin. Les autoriser sur la machine hôte :

```bash
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
```

Ce réglage affaiblit une protection du système. Il est
annulé au redémarrage. Sans lui, les tests de sandbox
échouent avec le statut `isolation_unavailable`.

2. Ollama n'écoute que sur 127.0.0.1, adresse que le
conteneur ne peut pas joindre. Ouvrir la configuration
du service avec `sudo systemctl edit ollama.service`
et ajouter :

```ini
[Service]
Environment="OLLAMA_HOST=172.17.0.1:11434"
```

Puis appliquer :

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

Ollama ne répond alors plus sur 127.0.0.1 : définir aussi
`OLLAMA_HOST=172.17.0.1:11434` pour la commande `ollama`.
Un pare-feu actif (`ufw`) peut bloquer l'accès. Ne pas
utiliser 0.0.0.0, qui exposerait Ollama au réseau local.

3. Le conteneur utilise l'identifiant 1000. Si `id -u`
affiche une autre valeur, les tests passent, mais les
scripts ne peuvent pas enregistrer dans `results/`.
Autoriser l'écriture :

```bash
chmod -R o+rwX results
```

## Installation manuelle (Linux ou WSL2)

Prérequis :

- Linux Ubuntu ou WSL2 sous Windows.
- Python 3.12.
- Git.
- Ollama.
- Bubblewrap.
- Node.js et npm pour le futur frontend.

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

Résultat attendu : 1235 tests réussis.

Les tests de sandbox nécessitent un environnement
Linux compatible avec Bubblewrap.

Démarrer l'API sans Docker :

uvicorn backend.main:application --factory --port 8010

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

L'API FastAPI est commencée dans `backend/` ;
l'interface React reste à développer.

## 9. Preuves scientifiques

Les résultats JSON nécessaires au fonctionnement
et aux tests sont conservés dans le dépôt.

Les captures (`captures/`) et les preuves terminales
historiques (`results/report_logs/`) sont versionnées
dans le dépôt. Voir docs/GUIDE_PREUVES.md.

Les preuves des étapes 13 à 16 sont placées dans
`results/etape_13/` à `results/etape_16/`, numérotées
à partir de 155.
