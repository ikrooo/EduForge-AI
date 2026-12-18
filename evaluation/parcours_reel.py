"""Parcours réel de l'étape 13 contre une API lancée (lot 13.8).

Enchaîne, par HTTP et avec deux comptes de test : import d'un support,
analyse, génération de deux QCM, vérification scientifique, puis rejet
de l'un et approbation de l'autre par un compte enseignant.

À lancer uniquement sur une base temporaire : les décisions prises ici
sont celles d'un compte de test, pas une validation pédagogique.

    python -m evaluation.parcours_reel --api http://127.0.0.1:8000 \\
        --support data/courses/cours_reel.pdf

Les mots de passe des deux comptes sont lus dans les variables
d'environnement EDUFORGE_AUTEUR_MDP et EDUFORGE_ENSEIGNANT_MDP.
"""

import argparse
import http.cookiejar
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TERMINAUX = {"succeeded", "failed", "cancelled", "interrupted"}


class Client:

    def __init__(self, base):
        self.base = base.rstrip("/")
        self.ouvreur = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    def appel(self, methode, chemin, corps=None, brut=None, attendu=(200,)):
        entetes = {}
        donnees = None
        if corps is not None:
            donnees = json.dumps(corps).encode()
            entetes["Content-Type"] = "application/json"
        elif brut is not None:
            donnees = brut
            entetes["Content-Type"] = "application/octet-stream"
        requete = urllib.request.Request(
            self.base + chemin, data=donnees, headers=entetes, method=methode
        )
        try:
            with self.ouvreur.open(requete, timeout=600) as reponse:
                statut, texte = reponse.status, reponse.read()
        except urllib.error.HTTPError as erreur:
            statut, texte = erreur.code, erreur.read()
        valeur = json.loads(texte) if texte else None
        if statut not in attendu:
            raise RuntimeError(f"{methode} {chemin} : {statut} {valeur}")
        return valeur


def journal(etape, message):
    print(f"[{time.strftime('%H:%M:%S')}] {etape:<14} {message}", flush=True)


def attendre(client, job_id, limite=3600):
    debut = time.monotonic()
    vus = 0
    while True:
        tache = client.appel("GET", f"/api/jobs/{job_id}")
        for evenement in (tache.get("evenements") or [])[vus:]:
            journal("  " + evenement["etape"], evenement["message"][:120])
        vus = len(tache.get("evenements") or [])
        if tache["statut"] in TERMINAUX:
            return tache
        if time.monotonic() - debut > limite:
            raise RuntimeError(f"tâche {job_id} non terminée après {limite} s")
        time.sleep(3)


def connecter(api, identifiant, variable):
    client = Client(api)
    client.appel("POST", "/api/auth/login", {
        "username": identifiant, "password": os.environ[variable],
    })
    return client


def main(arguments=None):
    lecteur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    lecteur.add_argument("--api", default="http://127.0.0.1:8000")
    lecteur.add_argument("--support", type=Path, required=True)
    lecteur.add_argument("--auteur", default="test-auteur")
    lecteur.add_argument("--enseignant", default="test-enseignant")
    lecteur.add_argument("--nombre", type=int, default=2)
    args = lecteur.parse_args(arguments)

    debut = time.monotonic()
    auteur = connecter(args.api, args.auteur, "EDUFORGE_AUTEUR_MDP")
    journal("connexion", f"{args.auteur} (auteur)")

    requete = urllib.parse.urlencode(
        {"nom": args.support.name, "droits_confirmes": "true"}
    )
    document = auteur.appel(
        "POST", f"/api/documents?{requete}",
        brut=args.support.read_bytes(), attendu=(200, 201),
    )
    document_id = document["document_id"]
    journal("import", f"{document_id} ({args.support.name})")

    tache = auteur.appel(
        "POST", f"/api/documents/{document_id}/analyse?relancer=false",
        attendu=(200, 202),
    )
    tache = attendre(auteur, tache["job_id"])
    journal("analyse", tache["statut"])
    if tache["statut"] != "succeeded":
        raise RuntimeError(f"analyse : {tache['erreur']}")

    objectifs = auteur.appel(
        "GET", f"/api/documents/{document_id}/objectifs"
    )["objectifs"]
    journal("objectifs", f"{len(objectifs)} extraits")
    for objectif in objectifs:
        journal("", f"{objectif['index']}. [{objectif['bloom']}] {objectif['objectif'][:90]}")

    contenus = []
    for numero in range(min(args.nombre, len(objectifs))):
        tache = auteur.appel("POST", "/api/generation", {
            "document_id": document_id, "objectif": numero,
            "type": "qcm", "difficulte": "Intermédiaire",
        }, attendu=(202,))
        tache = attendre(auteur, tache["job_id"])
        journal("génération", f"objectif {numero} : {tache['statut']}")
        if tache["statut"] == "succeeded":
            contenus.append(tache["resultat"]["content_id"])
        else:
            journal("", f"erreur : {tache['erreur']}")

    for content_id in contenus:
        rapport = auteur.appel(
            "POST", f"/api/contents/{content_id}/verification"
        )
        journal("vérification", f"{content_id} : {json.dumps(rapport, ensure_ascii=False)[:200]}")
        avis = auteur.appel("GET", f"/api/contents/{content_id}/critiques")
        journal("critique", f"{content_id} : {len(avis)} avis")

    try:
        auteur.appel("POST", f"/api/contents/{contenus[0]}/review", {
            "statut": "approved", "commentaire": "test de rôle",
        }, attendu=(403,))
        journal("droits", "approbation refusée au compte auteur (403)")
    except IndexError:
        pass

    enseignant = connecter(args.api, args.enseignant, "EDUFORGE_ENSEIGNANT_MDP")
    journal("connexion", f"{args.enseignant} (enseignant)")
    decisions = [
        ("rejected", "Rejet du parcours de test : compte de test, base temporaire."),
        ("approved", "Approbation du parcours de test : compte de test, base temporaire."),
    ]
    for content_id, (statut, commentaire) in zip(contenus, decisions):
        code = enseignant.appel("POST", f"/api/contents/{content_id}/review", {
            "statut": statut, "commentaire": commentaire,
        }, attendu=(200, 201, 409))
        detail = enseignant.appel("GET", f"/api/contents/{content_id}")
        journal("validation", f"{content_id} : demandé {statut}, statut {detail['statut']}")
        if detail["statut"] != statut:
            journal("", f"refus : {json.dumps(code, ensure_ascii=False)[:200]}")

    journal("fin", f"{time.monotonic() - debut:.1f} s, {len(contenus)} contenu(s)")
    return 0 if contenus else 1


if __name__ == "__main__":
    sys.exit(main())
