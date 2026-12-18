"""Étape 14 : modèle commun d'export et les quatre formats."""

import html
import io
import re
import zipfile

import pytest
from lxml import etree

from exports.model import (
    Code,
    ExportItem,
    Formule,
    Texte,
    decouper_enonce,
    from_content,
    from_variant,
    render_math,
    select_exportable,
)
from exports.formats import to_docx, to_gift, to_latex, to_moodle_xml
from tools.math_schemas import MathTask

ENONCE_DIFFICILE = (
    "Élève à ç œ « guillemets » : que vaut <b>a & b</b> avec {x} ~ 50 % ?\n"
    "```python\n"
    "def f(x):\n"
    "    if x > 0:\n"
    "        return x\n"
    "    return -x\n"
    "```\n"
    "Puis :\n"
    "```math\n"
    '{"operation": "solve", "expression": "x**2-9=0", "variable": "x"}\n'
    "```"
)


def ligne(type_, contenu, statut="approved", identifiant=None):
    identifiant = identifiant or {
        "qcm": "QCM-1", "pratique": "EX-1", "theorique": "EX-2",
        "fiche_revision": "SUM-1",
    }[type_]
    return {
        "content_id": identifiant, "content_type": type_,
        "concept": "notion « test »", "bloom_level": "Appliquer",
        "difficulty": "Facile", "status": statut,
        "payload_json": {"content": contenu},
    }


QCM = ligne("qcm", {
    "question": ENONCE_DIFFICILE,
    "option_a": "a & b", "option_b": "{x} ~ y", "option_c": "50 %",
    "option_d": "<b>gras</b>", "correct_answer": "B",
    "explanation": "EXPLICATION-SECRETE du QCM.",
})
PRATIQUE = ligne("pratique", {
    "statement": "Calculer la somme des entiers pairs de 2 à 10.",
    "expected_answer": "30", "explanation": "EXPLICATION-PRATIQUE",
    "solution_code": "total = 0\nfor i in range(2, 11, 2):\n    total += i",
})
THEORIQUE = ligne("theorique", {
    "statement": "Expliquer la différence entre liste et tuple.",
    "expected_answer": "REPONSE-ATTENDUE-THEORIQUE",
    "explanation": "EXPLICATION-THEORIQUE", "solution_code": "",
})
FICHE = ligne("fiche_revision", {
    "definition": "Une condition choisit un bloc.",
    "key_points": ["if teste", "else couvre le reste"],
    "example": "if x:\n    print(x)",
    "common_mistakes": ["oublier l'indentation"],
})
NUMERIQUE = {
    "variant_id": "NUM-V-1", "original_id": None,
    "template_id": "linear_equation", "variant_type": "numeric",
    "status": "approved",
    "payload_json": {
        "concept": "Equation du premier degre", "bloom_level": "Appliquer",
        "difficulty": "Intermédiaire", "expected_answer": "6",
        "explanation": "Isoler x : x = (24-6)/3. Resultat : 6.",
        "statement": "Resoudre l'equation 3*x + 6 = 24. Donner la valeur de x.",
    },
}

TOUS = [from_content(QCM), from_content(PRATIQUE), from_content(THEORIQUE),
        from_content(FICHE), from_variant(NUMERIQUE)]


def sans_balises(texte):
    return html.unescape(re.sub(r"<[^>]+>", "", texte))


# --- 14.1 : modèle commun ---

def test_enonce_decoupe_en_texte_code_et_formule():
    blocs = decouper_enonce(ENONCE_DIFFICILE)
    assert [type(b) for b in blocs] == [Texte, Code, Texte, Formule]
    assert blocs[1].code.startswith("def f(x):\n    if x > 0:")
    assert blocs[3].latex == "x^{2} - 9 = 0"
    assert blocs[3].consigne == "Résoudre l'équation suivante, d'inconnue x :"


@pytest.mark.parametrize("operation, expression, extra, consigne, latex", [
    ("calculate", "2+3*4", {}, "Calculer :", "2 + 3 \\cdot 4"),
    ("simplify", "(x**2-1)/(x-1)", {}, "Simplifier l'expression suivante :", None),
    ("solve", "x**2-9=0", {}, "Résoudre l'équation suivante, d'inconnue x :", "x^{2} - 9 = 0"),
    ("differentiate", "x**3", {}, "Dériver par rapport à x :", "x^{3}"),
    ("integrate", "2*x", {}, "Déterminer une primitive par rapport à x de :", None),
    ("definite_integral", "x", {"lower": "0", "upper": "1"}, "Calculer l'intégrale suivante :",
     "\\int_{0}^{1} x \\, dx"),
])
def test_une_consigne_par_operation(operation, expression, extra, consigne, latex):
    formule = render_math(MathTask(operation=operation, expression=expression, **extra))
    assert formule.consigne == consigne
    if latex is not None:
        assert formule.latex == latex
    assert formule.texte


def test_qcm_converti():
    item = from_content(QCM)
    assert item.type == "qcm" and item.identifiant == "QCM-1"
    assert item.options == ("a & b", "{x} ~ y", "50 %", "<b>gras</b>")
    assert item.bonne_reponse == "B"
    assert item.explication == "EXPLICATION-SECRETE du QCM."


def test_variante_numerique_accentuee_a_l_export():
    item = from_variant(NUMERIQUE)
    assert item.type == "pratique" and item.reponse_attendue == "6"
    assert item.enonce[0].texte.startswith("Résoudre l'équation 3*x + 6 = 24.")
    assert item.notion == "Équation du premier degré"
    assert "Résultat" in item.explication
    # la ligne d'origine n'est pas modifiée
    assert NUMERIQUE["payload_json"]["statement"].startswith("Resoudre")


def test_permutation_reprend_le_qcm_de_la_variante():
    variante = {
        "variant_id": "QCM-V-1", "original_id": "QCM-1", "template_id": None,
        "variant_type": "option_shuffle", "status": "pending_review",
        "payload_json": {"content": QCM["payload_json"] | {
            "concept": "c", "bloom_level": "Comprendre", "difficulty": "Facile",
        }},
    }
    item = from_variant(variante)
    assert item.identifiant == "QCM-V-1" and item.type == "qcm"
    assert item.statut == "pending_review"


def test_fiche_convertie_en_blocs():
    item = from_content(FICHE)
    textes = " ".join(b.texte for b in item.enonce if isinstance(b, Texte))
    assert "Une condition choisit un bloc." in textes
    assert "oublier l'indentation" in textes
    assert any(isinstance(b, Code) and "print(x)" in b.code for b in item.enonce)


def test_selection_sans_brouillon_ne_garde_que_les_approuves():
    items = [from_content(QCM), from_content(ligne("qcm", QCM["payload_json"]["content"],
                                                    statut="pending_review", identifiant="QCM-2"))]
    assert [i.identifiant for i in select_exportable(items, brouillon=False)] == ["QCM-1"]
    assert len(select_exportable(items, brouillon=True)) == 2


# --- 14.2 : Moodle XML ---

def questions_moodle(donnees):
    racine = etree.fromstring(donnees)
    questions = {}
    for question in racine.findall("question"):
        questions.setdefault(question.get("type"), question)
    return questions


def test_moodle_xml_types_et_reponses():
    questions = questions_moodle(to_moodle_xml(TOUS, "EduForge/Python"))
    assert questions["category"].findtext("category/text") == "$course$/top/EduForge/Python"
    qcm = questions["multichoice"]
    assert qcm.findtext("single") == "true"
    fractions = [a.get("fraction") for a in qcm.findall("answer")]
    assert fractions == ["0", "100", "0", "0"]
    assert sans_balises(qcm.findall("answer")[1].findtext("text")) == "{x} ~ y"
    assert questions["numerical"].findtext("answer/text") == "30"
    assert "REPONSE-ATTENDUE-THEORIQUE" in questions["essay"].findtext("graderinfo/text")
    assert "description" in questions


def test_moodle_xml_textes_identiques_apres_relecture():
    qcm = questions_moodle(to_moodle_xml([from_content(QCM)], "c"))["multichoice"]
    texte = qcm.findtext("questiontext/text")
    assert "<pre><code>def f(x):\n    if x &gt; 0:" in texte
    assert "\\(x^{2} - 9 = 0\\)" in texte
    lisible = sans_balises(texte)
    assert "Élève à ç œ « guillemets » : que vaut <b>a & b</b> avec {x} ~ 50 % ?" in lisible


def test_moodle_brouillon_signale():
    qcm = questions_moodle(to_moodle_xml([from_content(QCM)], "c", brouillon=True))["multichoice"]
    assert "BROUILLON, NON VALIDÉ" in qcm.findtext("questiontext/text")


# --- 14.3 : GIFT ---

def lire_gift(texte):
    """Petit lecteur GIFT de test : titre, énoncé et réponses, échappements retirés."""
    def sans_echappement(s):
        return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) == "n" else m.group(1), s)

    questions = []
    for bloc in re.split(r"\n\s*\n", texte.strip()):
        if bloc.startswith("$CATEGORY:") or bloc.startswith("//"):
            continue
        titre = re.match(r"::((?:\\.|[^:\\])*)::", bloc)
        corps = bloc[titre.end():] if titre else bloc
        accolade = re.search(r"(?<!\\)\{((?:\\.|[^}\\])*)\}\s*$", corps)
        reponses = None
        if accolade:
            reponses = [
                (r[0], sans_echappement(r[1:].strip()))
                for r in re.findall(r"[=~#](?:\\.|[^=~\\])*", accolade.group(1))
            ]
            corps = corps[:accolade.start()]
        questions.append({
            "titre": sans_echappement(titre.group(1)) if titre else None,
            "enonce": sans_echappement(corps.removeprefix("[html]")),
            "reponses": reponses,
        })
    return questions


def test_gift_aller_retour():
    questions = lire_gift(to_gift(TOUS, "EduForge"))
    qcm, pratique, theorique, fiche, numerique = questions
    assert qcm["reponses"] == [("~", html.escape("a & b", quote=False)),
                               ("=", "{x} ~ y"), ("~", "50 %"),
                               ("~", html.escape("<b>gras</b>", quote=False))]
    assert "<pre><code>def f(x):\n    if x &gt; 0:" in qcm["enonce"]
    assert "Élève à ç œ « guillemets »" in qcm["enonce"]
    assert pratique["reponses"] == [("#", "30")]
    assert theorique["reponses"] == []
    assert "REPONSE-ATTENDUE-THEORIQUE" not in to_gift(TOUS, "EduForge")
    assert fiche["reponses"] is None
    assert numerique["reponses"] == [("#", "6")]


def test_gift_echappe_les_caracteres_speciaux():
    texte = to_gift([from_content(QCM)], "c")
    assert "\\{x\\} \\~ y" in texte
    assert "50 %" in texte
    assert "\\:" in texte  # le deux-points de l'énoncé


# --- 14.4 et 14.5 : DOCX et LaTeX ---

def texte_docx(donnees):
    with zipfile.ZipFile(io.BytesIO(donnees)) as archive:
        return archive.read("word/document.xml").decode("utf-8")


SECRETS = ["EXPLICATION-SECRETE", "EXPLICATION-PRATIQUE", "REPONSE-ATTENDUE-THEORIQUE",
           "EXPLICATION-THEORIQUE", "range(2, 11, 2)"]


@pytest.mark.parametrize("produire", [
    lambda items, version: texte_docx(to_docx(items, version)),
    lambda items, version: to_latex(items, version),
], ids=["docx", "latex"])
def test_version_etudiant_sans_corrige(produire):
    etudiant = produire(TOUS, "etudiant")
    enseignant = produire(TOUS, "enseignant")
    for secret in SECRETS:
        assert secret not in etudiant, secret
        assert secret in enseignant, secret


def test_docx_relu_par_python_docx():
    import docx

    document = docx.Document(io.BytesIO(to_docx(TOUS, "enseignant")))
    textes = [p.text for p in document.paragraphs]
    assert any("Élève à ç œ « guillemets »" in t for t in textes)
    code = [p for p in document.paragraphs if p.text.startswith("def f(x):")]
    assert code and code[0].runs[0].font.name == "JetBrains Mono"
    assert "    if x > 0:" in code[0].text
    xml = texte_docx(to_docx(TOUS, "enseignant"))
    formule = re.search(r"<m:oMath\b.*?</m:oMath>", xml, re.DOTALL)
    assert formule and "x^2 - 9 = 0" in formule.group(0)


def test_docx_brouillon_signale():
    assert "BROUILLON, NON VALIDÉ" in texte_docx(to_docx(TOUS, "etudiant", brouillon=True))


def test_latex_echappe_les_caracteres_speciaux():
    source = to_latex([from_content(QCM)], "etudiant")
    assert "a \\& b" in source
    assert "\\{x\\} \\textasciitilde{} 50 \\%" in source
    assert "\\begin{lstlisting}\ndef f(x):\n    if x > 0:" in source
    assert "\\[ x^{2} - 9 = 0 \\]" in source
    assert source.count("\\begin{") == source.count("\\end{")


def test_version_inconnue_refusee():
    with pytest.raises(ValueError):
        to_latex(TOUS, "parent")
