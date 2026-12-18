"""Comparaison de réglages de génération sur les mêmes objectifs (lot 16.1).

    python -m evaluation.campaign --par-configuration 20 --sortie results/etape_16/campagne.json

Mesure la cohérence automatique (la sortie du programme est-elle la réponse
annoncée ?). Ce n'est pas l'exactitude pédagogique, qui demande un évaluateur.
"""

import argparse
import json
import time
from pathlib import Path

import config
from agents import generator
from agents.schemas import LearningObjective
from config import RESULTS_DIR
from tools.content_checks import check_content, similarite_exemple
from tools.practical_verifier import verify_practical_exercise

CONSIGNE_FINALE = (
    "\n\nRAPPEL FINAL : le programme affiche son resultat avec print. "
    "expected_answer contient exactement le texte affiche par le programme, "
    "sans phrase autour. N'utilise pas l'exemple ci-dessus.\n"
)


def reponse_calculee(item):
    """Remplace la réponse annoncée par la sortie de la sandbox.

    La réponse devient celle du programme, pas celle de l'énoncé : que le
    programme réponde bien à l'énoncé reste à valider par un humain.
    """
    rapport = verify_practical_exercise(item)
    if rapport.status != "incorrect" or not rapport.computed_answer:
        return item, False
    contenu = item.content.model_copy(update={"expected_answer": rapport.computed_answer})
    return item.model_copy(update={"content": contenu}), True


def charger_objectifs():
    """Objectifs des deux cours analysés, avec leur passage."""
    passages = {}
    for nom in ("document_chunks.json", "real_course_chunks.json"):
        for passage in json.loads((RESULTS_DIR / nom).read_text(encoding="utf-8")):
            passages[passage["chunk_id"]] = passage
    couples = []
    for nom in ("analysis_cours_reel.json", "analysis_cours_test_python.json"):
        for brut in json.loads((RESULTS_DIR / nom).read_text(encoding="utf-8"))["objectives"]:
            if brut["source_id"] in passages:
                couples.append((LearningObjective.model_validate(brut), passages[brut["source_id"]]))
    return couples


def mesurer(nom, prompt, couples, nombre):
    chemin, essais = generator.EXERCISE_PROMPT_PATH, []
    generator.EXERCISE_PROMPT_PATH = prompt
    try:
        for n in range(nombre):
            objectif, passage = couples[n % len(couples)]
            debut = time.perf_counter()
            essai = {"objectif": objectif.objective}
            try:
                item = generator.generate_exercise(objectif, passage, "pratique", "Facile")
            except (RuntimeError, ValueError) as erreur:
                essai.update(statut="echec_generation", erreur=str(erreur)[:200])
            else:
                rapport = verify_practical_exercise(item)
                _, change = reponse_calculee(item)
                essai.update(
                    statut=rapport.status, motif=rapport.explanation,
                    problemes=[p.message for p in rapport.issues], annonce=rapport.expected_answer, calcule=rapport.computed_answer,
                    reponse_remplacable=change, similarite_exemple=round(similarite_exemple(item), 3),
                    anomalies=[p.description for p in check_content(item)],
                    contenu=item.content.model_dump())
            essai["duree_s"] = round(time.perf_counter() - debut, 2)
            essais.append(essai)
            print(nom, n + 1, essai["statut"], essai["duree_s"], flush=True)
    finally:
        generator.EXERCISE_PROMPT_PATH = chemin
    statuts = [e["statut"] for e in essais]
    return {
        "configuration": nom, "generations": nombre,
        "statuts": {s: statuts.count(s) for s in sorted(set(statuts))},
        "coherents": statuts.count("verified"),
        "coherents_avec_reponse_calculee": statuts.count("verified")
        + sum(e.get("reponse_remplacable", False) for e in essais),
        "recopies_exemple": sum(e.get("similarite_exemple", 0) > 0.85 for e in essais),
        "duree_totale_s": round(sum(e["duree_s"] for e in essais), 1), "essais": essais}


def main():
    lecteur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    lecteur.add_argument("--par-configuration", type=int, default=20)
    lecteur.add_argument("--sortie", type=Path, required=True)
    options = lecteur.parse_args()

    couples = charger_objectifs()
    # Le prompt modifié vit dans un fichier temporaire : celui du dépôt ne change pas.
    modifie = Path("/tmp/generator_exercise_rappel.txt")
    modifie.write_text(generator.EXERCISE_PROMPT_PATH.read_text(encoding="utf-8") + CONSIGNE_FINALE, encoding="utf-8")
    resultat = {
        "modele": config.OLLAMA_MODEL, "objectifs": len(couples),
        "consigne_finale": CONSIGNE_FINALE.strip(),
        "configurations": [
            mesurer("prompt actuel", generator.EXERCISE_PROMPT_PATH, couples, options.par_configuration),
            mesurer("rappel en fin de prompt", modifie, couples, options.par_configuration)]}
    options.sortie.write_text(json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for c in resultat["configurations"]:
        print(c["configuration"], c["statuts"], "recopies :", c["recopies_exemple"], "durée :", c["duree_totale_s"])


if __name__ == "__main__":
    main()
