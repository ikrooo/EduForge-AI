# Consignes officielles — Projet 10

## Sujet

Générateur agentique de contenus pédagogiques et
d'évaluations alignés sur les référentiels.

- Axe : Éducation et formation.
- Nature : GenAI + Agentique + Vérification.
- Difficulté : 3/5.

## Contexte et besoin réel

Les enseignants consacrent beaucoup de temps à préparer
les supports, TD, QCM et examens.

Les contenus générés naïvement par LLM contiennent des
erreurs et ne respectent pas toujours les objectifs
d'apprentissage ni la taxonomie de Bloom.

## Objectifs

- Générer à partir d'un cours PDF ou slides des QCM,
  exercices et corrigés alignés sur les objectifs.
- Vérifier automatiquement l'exactitude par agent
  critique, exécution de code et calcul symbolique.
- Calibrer la difficulté et produire plusieurs
  versions anti-fraude.

## Fonctionnalités attendues

- Agent analyste du cours.
- Extraction des notions et objectifs.
- Agent générateur et agent critique.
- Boucle de réflexion.
- Export Moodle XML, GIFT, DOCX et LaTeX.
- Analyse psychométrique après passation.
- Indice de difficulté et discrimination.

## Technologies suggérées

LlamaIndex/LangGraph, SymPy, sandbox Python,
DSPy pour l'optimisation des prompts et Streamlit.

## Choix technique du projet

LangGraph, SymPy, Bubblewrap, DSPy et SQLite.

React et FastAPI sont retenus pour la future interface,
Streamlit étant une technologie suggérée et non imposée.

## Données

Supports de cours de l'établissement avec accord
des enseignants et banques de questions existantes.

## Livrables

- Outil auteur.
- Banque de questions validées.
- Étude comparative des contenus générés et humains.

## Indicateurs d'évaluation

- Taux de questions correctes après vérification >= 95 %.
- Évaluation par des enseignants.
- Temps gagné.

## Points de vigilance

- Fiabilité.
- Droits sur les contenus.
- Biais de difficulté.
