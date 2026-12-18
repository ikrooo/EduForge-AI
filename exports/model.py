"""Modèle commun aux quatre formats d'export (lot 14.1).

Un contenu de la banque ou une variante devient un ExportItem : son énoncé
est découpé en blocs (texte, code, formule) que chaque format rend à sa
manière. Les lignes de la base ne sont jamais modifiées.
"""

import json
import re
from dataclasses import dataclass, field

import sympy as sp

from tools.math_parser import parse_math
from tools.math_schemas import MathTask
from tools.math_task_extractor import extract_math_task

BROUILLON = "BROUILLON, NON VALIDÉ"


@dataclass(frozen=True)
class Texte:
    texte: str


@dataclass(frozen=True)
class Code:
    code: str
    langage: str = "python"


@dataclass(frozen=True)
class Formule:
    latex: str
    texte: str
    consigne: str


Bloc = Texte | Code | Formule


@dataclass(frozen=True)
class ExportItem:
    identifiant: str
    type: str
    enonce: tuple = ()
    options: tuple = ()
    bonne_reponse: str | None = None
    reponse_attendue: str | None = None
    explication: str = ""
    code_solution: str = ""
    statut: str = "pending_review"
    notion: str = ""
    bloom: str = ""
    difficulte: str | None = None
    points: tuple = field(default=())

    @property
    def reponse_numerique(self):
        """Valeur numérique de la réponse attendue, ou None si elle est textuelle."""
        if self.type != "pratique" or not self.reponse_attendue:
            return None
        try:
            return float(self.reponse_attendue.strip().replace(",", "."))
        except ValueError:
            return None


# --- Formules ---

CONSIGNES = {
    "calculate": "Calculer :",
    "simplify": "Simplifier l'expression suivante :",
    "solve": "Résoudre l'équation suivante, d'inconnue {v} :",
    "differentiate": "Dériver par rapport à {v} :",
    "integrate": "Déterminer une primitive par rapport à {v} de :",
    "definite_integral": "Calculer l'intégrale suivante :",
}


def _latex(expression):
    # Sans évaluation : « Calculer 2 + 3*4 » ne doit pas afficher 14.
    with sp.evaluate(False):
        resultat = parse_math(expression)
    if not resultat.valid:
        raise ValueError(resultat.error or "Expression invalide.")
    return sp.latex(resultat.expression, order="none")


def _lisible(expression):
    return re.sub(r"\s*([=+\-])\s*", r" \1 ", expression.replace("**", "^")).strip()


def render_math(task: MathTask) -> Formule:
    consigne = CONSIGNES[task.operation].format(v=task.variable)
    if task.operation == "solve":
        gauche, droite = task.expression.split("=")
        latex = f"{_latex(gauche)} = {_latex(droite)}"
    elif task.operation == "definite_integral":
        latex = (
            f"\\int_{{{_latex(task.lower)}}}^{{{_latex(task.upper)}}} "
            f"{_latex(task.expression)} \\, d{task.variable}"
        )
    else:
        latex = _latex(task.expression)
    texte = _lisible(task.expression)
    if task.operation == "definite_integral":
        texte = f"intégrale de {task.lower} à {task.upper} de {texte} d{task.variable}"
    return Formule(latex=latex, texte=texte, consigne=consigne)


# --- Énoncés ---

BLOC = re.compile(r"^[ \t]*```([A-Za-z0-9_+-]*)[ \t]*\r?\n(.*?)^[ \t]*```[ \t]*$",
                  re.MULTILINE | re.DOTALL)


def decouper_enonce(texte):
    """Découpe un énoncé en blocs : texte, code entre ``` et formule ```math."""
    blocs = []
    position = 0
    for bloc in BLOC.finditer(texte or ""):
        avant = texte[position:bloc.start()].strip()
        if avant:
            blocs.append(Texte(avant))
        langage, corps = bloc.group(1).lower(), bloc.group(2).rstrip("\n")
        if langage == "math":
            extraction = extract_math_task(bloc.group(0))
            if extraction.task is not None:
                blocs.append(render_math(extraction.task))
            else:
                blocs.append(Code(corps, "text"))
        else:
            blocs.append(Code(corps, langage or "text"))
        position = bloc.end()
    reste = (texte or "")[position:].strip()
    if reste:
        blocs.append(Texte(reste))
    return tuple(blocs)


# --- Accents des variantes numériques ---
# Les modèles paramétriques sont écrits sans accents ; la correspondance
# est appliquée au texte exporté, jamais aux preuves d'origine.

ACCENTS = {
    "Resoudre": "Résoudre", "resoudre": "résoudre",
    "Equation": "Équation", "equation": "équation",
    "degre": "degré", "Resultat": "Résultat", "resultat": "résultat",
    "resistance": "résistance", "traversee": "traversée",
    "amperes": "ampères", "elements": "éléments", "Elements": "Éléments",
}
MOT = re.compile(r"\b(" + "|".join(ACCENTS) + r")\b")


def accentuer(texte):
    return MOT.sub(lambda m: ACCENTS[m.group(1)], texte or "")


# --- Conversion des lignes de la base ---

def _charger(valeur):
    return json.loads(valeur) if isinstance(valeur, str) else (valeur or {})


def _depuis_payload(identifiant, type_, payload, statut, notion, bloom, difficulte):
    contenu = payload.get("content", {})
    commun = dict(
        identifiant=identifiant, type=type_, statut=statut,
        notion=notion or payload.get("concept", ""),
        bloom=bloom or payload.get("bloom_level", ""),
        difficulte=difficulte or payload.get("difficulty"),
    )
    if type_ == "qcm":
        return ExportItem(
            enonce=decouper_enonce(contenu.get("question", "")),
            options=tuple(contenu.get(f"option_{l}", "") for l in "abcd"),
            bonne_reponse=(contenu.get("correct_answer") or "").strip().upper() or None,
            explication=contenu.get("explanation", ""),
            **commun,
        )
    if type_ in ("pratique", "theorique"):
        return ExportItem(
            enonce=decouper_enonce(contenu.get("statement", "")),
            reponse_attendue=str(contenu.get("expected_answer", "") or "") or None,
            explication=contenu.get("explanation", ""),
            code_solution=contenu.get("solution_code", "") or "",
            **commun,
        )
    if type_ == "fiche_revision":
        blocs = []
        if contenu.get("definition"):
            blocs.append(Texte("Définition : " + contenu["definition"]))
        if contenu.get("key_points"):
            blocs.append(Texte("Points clés : " + " ; ".join(contenu["key_points"]) + "."))
        if contenu.get("example"):
            blocs.append(Texte("Exemple :"))
            blocs.append(Code(contenu["example"]))
        if contenu.get("common_mistakes"):
            blocs.append(Texte("Erreurs fréquentes : " + " ; ".join(contenu["common_mistakes"]) + "."))
        return ExportItem(enonce=tuple(blocs), **commun)
    raise ValueError(f"Type de contenu non exportable : {type_}.")


def from_content(row) -> ExportItem:
    return _depuis_payload(
        row["content_id"], row["content_type"], _charger(row["payload_json"]),
        row["status"], row.get("concept"), row.get("bloom_level"), row.get("difficulty"),
    )


def from_variant(row) -> ExportItem:
    payload = _charger(row["payload_json"])
    if row["variant_type"] == "numeric":
        # Structure à plat, sans bloc « content ».
        return ExportItem(
            identifiant=row["variant_id"], type="pratique", statut=row["status"],
            enonce=(Texte(accentuer(payload.get("statement", ""))),),
            reponse_attendue=str(payload.get("expected_answer", "")) or None,
            explication=accentuer(payload.get("explanation", "")),
            notion=accentuer(payload.get("concept", "")),
            bloom=payload.get("bloom_level", ""),
            difficulte=payload.get("difficulty"),
        )
    contenu = payload["content"]
    return _depuis_payload(
        row["variant_id"], contenu.get("question_type", "qcm"), contenu,
        row["status"], contenu.get("concept"), contenu.get("bloom_level"),
        contenu.get("difficulty"),
    )


def select_exportable(items, brouillon: bool):
    """Sans brouillon : seulement les contenus approuvés par un enseignant."""
    return [i for i in items if brouillon or i.statut == "approved"]
