"""Lecture d'un fichier de réponses anonymes (lot 15.1)."""

import csv
import io
import unicodedata
from dataclasses import dataclass, field

COLONNES = ("participant", "item", "reponse")
PERSONNELLES = {"nom", "prenom", "email", "cne"}


class FichierRefuse(ValueError):
    pass


@dataclass
class ResponseImport:
    lignes: list = field(default_factory=list)
    rejets: list = field(default_factory=list)
    avertissements: list = field(default_factory=list)
    numeros: list = field(default_factory=list)  # ligne du fichier de chaque réponse


def _entete(texte):
    sans_accent = unicodedata.normalize("NFD", texte.strip().lower())
    return "".join(c for c in sans_accent if not unicodedata.combining(c))


def parse_responses_csv(data: bytes) -> ResponseImport:
    try:
        texte = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FichierRefuse("Le fichier doit être encodé en UTF-8.") from None

    premiere = texte.split("\n", 1)[0]
    separateur = ";" if ";" in premiere else ","
    try:
        rangees = list(csv.reader(io.StringIO(texte), delimiter=separateur))
    except csv.Error:
        raise FichierRefuse("Fichier CSV illisible.") from None
    entetes = [_entete(c) for c in rangees[0]] if rangees else []

    interdites = PERSONNELLES.intersection(entetes)
    if interdites:
        raise FichierRefuse(
            "Colonne personnelle interdite : " + ", ".join(sorted(interdites))
            + ". Remplacez l'identité par un pseudonyme.")
    if any(c not in entetes for c in COLONNES):
        raise FichierRefuse("Colonnes attendues : participant;item;reponse.")

    resultat = ResponseImport()
    ignorees = [c for c in entetes if c not in COLONNES]
    if ignorees:
        resultat.avertissements.append("Colonnes ignorées : " + ", ".join(ignorees) + ".")

    place = [entetes.index(c) for c in COLONNES]
    vus = set()
    for numero, rangee in enumerate(rangees[1:], 2):
        if not any(c.strip() for c in rangee):
            continue
        if len(rangee) <= max(place):
            resultat.rejets.append({"ligne": numero, "raison": "colonnes manquantes"})
            continue
        participant, item, reponse = (rangee[i].strip() for i in place)
        if not participant or not item:
            resultat.rejets.append({"ligne": numero, "raison": "participant ou item absent"})
        elif (participant, item) in vus:
            resultat.rejets.append({"ligne": numero, "raison": "doublon"})
        else:
            vus.add((participant, item))
            resultat.lignes.append((participant, item, reponse or None))
            resultat.numeros.append(numero)
    if not resultat.lignes and not resultat.rejets:
        raise FichierRefuse("Le fichier ne contient aucune réponse.")
    return resultat
