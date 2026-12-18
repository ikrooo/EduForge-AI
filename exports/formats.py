"""Les quatre formats d'export (lots 14.2 à 14.5).

Moodle XML et GIFT contiennent toujours les bonnes réponses : ils sont
destinés à l'enseignant. DOCX et LaTeX existent en version « etudiant »
(sans réponses, explications ni corrigés) et « enseignant ».
"""

import html
import io
import re

from lxml import etree

from exports.model import BROUILLON, Code, ExportItem, Formule, Texte

VERSIONS = ("etudiant", "enseignant")
LETTRES = "ABCD"
LIBELLES = {
    "qcm": "QCM", "pratique": "Exercice pratique",
    "theorique": "Question théorique", "fiche_revision": "Fiche de révision",
}


def _verifier_version(version):
    if version not in VERSIONS:
        raise ValueError(f"Version inconnue : {version}. Attendu : etudiant ou enseignant.")


def _titre(item: ExportItem):
    return f"{item.identifiant} {item.notion}".strip()


# --- HTML commun à Moodle XML et GIFT ---

def _html(texte):
    return html.escape(texte, quote=False)


def blocs_html(item: ExportItem, brouillon=False):
    parties = [f"<p><strong>{BROUILLON}</strong></p>"] if brouillon else []
    for bloc in item.enonce:
        if isinstance(bloc, Texte):
            parties.append("<p>" + _html(bloc.texte).replace("\n", "<br>") + "</p>")
        elif isinstance(bloc, Code):
            parties.append(f"<pre><code>{_html(bloc.code)}</code></pre>")
        elif isinstance(bloc, Formule):
            parties.append(f"<p>{_html(bloc.consigne)}</p><p>\\({_html(bloc.latex)}\\)</p>")
    return "".join(parties)


def corrige_html(item: ExportItem):
    parties = []
    if item.reponse_attendue:
        parties.append(f"<p>Réponse attendue : {_html(item.reponse_attendue)}</p>")
    if item.explication:
        parties.append(f"<p>{_html(item.explication)}</p>")
    if item.code_solution:
        parties.append(f"<pre><code>{_html(item.code_solution)}</code></pre>")
    return "".join(parties)


# --- 14.2 : Moodle XML ---

def _texte(parent, balise, valeur, format_="html"):
    noeud = etree.SubElement(parent, balise, format=format_) if format_ else etree.SubElement(parent, balise)
    etree.SubElement(noeud, "text").text = valeur
    return noeud


def to_moodle_xml(items, categorie, brouillon=False) -> bytes:
    quiz = etree.Element("quiz")
    entete = etree.SubElement(quiz, "question", type="category")
    _texte(entete, "category", f"$course$/top/{categorie}", format_=None)

    for item in items:
        if item.type == "qcm":
            type_ = "multichoice"
        elif item.type == "fiche_revision":
            type_ = "description"
        elif item.reponse_numerique is not None:
            type_ = "numerical"
        else:
            type_ = "essay"

        question = etree.SubElement(quiz, "question", type=type_)
        _texte(question, "name", (f"[{BROUILLON}] " if brouillon else "") + _titre(item), None)
        _texte(question, "questiontext", blocs_html(item, brouillon))
        _texte(question, "generalfeedback", _html(item.explication) if type_ != "essay" else "")
        etree.SubElement(question, "defaultgrade").text = "0" if type_ == "description" else "1"
        etree.SubElement(question, "penalty").text = "0"
        etree.SubElement(question, "hidden").text = "0"
        etree.SubElement(question, "idnumber").text = item.identifiant

        if type_ == "multichoice":
            etree.SubElement(question, "single").text = "true"
            etree.SubElement(question, "shuffleanswers").text = "true"
            etree.SubElement(question, "answernumbering").text = "ABCD"
            for lettre, option in zip(LETTRES, item.options):
                fraction = "100" if lettre == item.bonne_reponse else "0"
                reponse = _texte(question, "answer", _html(option))
                reponse.set("fraction", fraction)
                _texte(reponse, "feedback", "")
        elif type_ == "numerical":
            reponse = etree.SubElement(question, "answer", fraction="100")
            etree.SubElement(reponse, "text").text = item.reponse_attendue.strip()
            etree.SubElement(reponse, "tolerance").text = "0"
            _texte(reponse, "feedback", _html(item.explication))
        elif type_ == "essay":
            etree.SubElement(question, "responseformat").text = "editor"
            etree.SubElement(question, "responserequired").text = "1"
            etree.SubElement(question, "responsefieldlines").text = "15"
            _texte(question, "graderinfo", corrige_html(item))
            _texte(question, "responsetemplate", "")

    return etree.tostring(quiz, xml_declaration=True, encoding="UTF-8", pretty_print=True)


# --- 14.3 : GIFT ---

GIFT_SPECIAUX = re.compile(r"([~=#{}:\\])")


def echapper_gift(texte):
    return GIFT_SPECIAUX.sub(r"\\\1", texte).replace("\n", "\\n")


def to_gift(items, categorie, brouillon=False) -> str:
    lignes = [f"$CATEGORY: $course$/top/{categorie}", ""]
    for item in items:
        if item.type == "qcm" and any(item.options):
            reponses = " ".join(
                ("=" if lettre == item.bonne_reponse else "~") + echapper_gift(_html(option))
                for lettre, option in zip(LETTRES, item.options)
            )
            fin = "{" + reponses + "}"
        elif item.type == "fiche_revision":
            fin = ""
        elif item.reponse_numerique is not None:
            fin = "{#" + echapper_gift(item.reponse_attendue.strip()) + "}"
        else:
            # Pas d'équivalent de graderinfo en GIFT : le corrigé est omis.
            fin = "{}"
        titre = (f"[{BROUILLON}] " if brouillon else "") + _titre(item)
        lignes.append(f"::{echapper_gift(titre)}::[html]"
                      f"{echapper_gift(blocs_html(item, brouillon))}{fin}")
        lignes.append("")
    return "\n".join(lignes)


# --- 14.4 : DOCX ---

POLICE_TEXTE = "Inter"
POLICE_CODE = "JetBrains Mono"
OMML = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def _formule_docx(document, formule: Formule):
    from docx.oxml import parse_xml

    paragraphe = document.add_paragraph()
    texte = html.escape(formule.texte, quote=False)
    paragraphe._p.append(parse_xml(
        f'<m:oMathPara xmlns:m="{OMML}"><m:oMath><m:r><m:t>{texte}</m:t>'
        f"</m:r></m:oMath></m:oMathPara>"
    ))


def _code_docx(document, code):
    from docx.shared import Pt

    paragraphe = document.add_paragraph()
    run = paragraphe.add_run(code)
    run.font.name = POLICE_CODE
    run.font.size = Pt(9.5)
    return paragraphe


def _blocs_docx(document, blocs):
    for bloc in blocs:
        if isinstance(bloc, Texte):
            document.add_paragraph(bloc.texte)
        elif isinstance(bloc, Code):
            _code_docx(document, bloc.code)
        elif isinstance(bloc, Formule):
            document.add_paragraph(bloc.consigne)
            _formule_docx(document, bloc)


def to_docx(items, version, brouillon=False) -> bytes:
    import docx

    _verifier_version(version)
    document = docx.Document()
    document.styles["Normal"].font.name = POLICE_TEXTE
    document.add_heading("EduForge AI : " + ("corrigé enseignant" if version == "enseignant"
                                             else "sujet étudiant"), level=1)
    if brouillon:
        document.add_paragraph().add_run(BROUILLON).bold = True

    for numero, item in enumerate(items, 1):
        document.add_heading(f"{numero}. {LIBELLES.get(item.type, item.type)} : {item.notion}", level=2)
        _blocs_docx(document, item.enonce)
        if item.type == "qcm":
            for lettre, option in zip(LETTRES, item.options):
                document.add_paragraph(f"{lettre}. {option}")
        elif item.type != "fiche_revision" and version == "etudiant":
            document.add_paragraph("Réponse : " + "_" * 60)

        if version == "enseignant" and item.type != "fiche_revision":
            if item.bonne_reponse:
                document.add_paragraph(f"Bonne réponse : {item.bonne_reponse}")
            if item.reponse_attendue:
                document.add_paragraph(f"Réponse attendue : {item.reponse_attendue}")
            if item.explication:
                document.add_paragraph(f"Explication : {item.explication}")
            if item.code_solution:
                _code_docx(document, item.code_solution)

    tampon = io.BytesIO()
    document.save(tampon)
    return tampon.getvalue()


# --- 14.5 : LaTeX ---

LATEX_SPECIAUX = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%", "_": r"\_",
    "&": r"\&", "#": r"\#", "$": r"\$", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}
LATEX_MOTIF = re.compile("|".join(re.escape(c) for c in LATEX_SPECIAUX))


def echapper_latex(texte):
    return LATEX_MOTIF.sub(lambda m: LATEX_SPECIAUX[m.group(0)], texte)


PREAMBULE = r"""\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[french]{babel}
\usepackage{amsmath,amssymb}
\usepackage{listings}
\lstset{basicstyle=\ttfamily\small,columns=fullflexible,keepspaces=true,
  literate={é}{{\'e}}1 {è}{{\`e}}1 {ê}{{\^e}}1 {à}{{\`a}}1 {ç}{{\c{c}}}1
           {ù}{{\`u}}1 {î}{{\^i}}1 {ô}{{\^o}}1 {É}{{\'E}}1 {œ}{{\oe}}1}
"""


def _blocs_latex(blocs):
    lignes = []
    for bloc in blocs:
        if isinstance(bloc, Texte):
            lignes.append(echapper_latex(bloc.texte) + "\n")
        elif isinstance(bloc, Code):
            lignes.append("\\begin{lstlisting}\n" + bloc.code + "\n\\end{lstlisting}\n")
        elif isinstance(bloc, Formule):
            lignes.append(echapper_latex(bloc.consigne) + f"\n\\[ {bloc.latex} \\]\n")
    return lignes


def to_latex(items, version, brouillon=False) -> str:
    _verifier_version(version)
    lignes = [PREAMBULE, "\\begin{document}\n",
              "\\section*{EduForge AI : " + ("corrigé enseignant" if version == "enseignant"
                                             else "sujet étudiant") + "}\n"]
    if brouillon:
        lignes.append("\\textbf{" + BROUILLON + "}\n")
    for numero, item in enumerate(items, 1):
        lignes.append(f"\\subsection*{{{numero}. {LIBELLES.get(item.type, item.type)} : "
                      f"{echapper_latex(item.notion)}}}\n")
        lignes.extend(_blocs_latex(item.enonce))
        if item.type == "qcm":
            lignes.append("\\begin{itemize}\n")
            for lettre, option in zip(LETTRES, item.options):
                lignes.append(f"  \\item[{lettre}.] {echapper_latex(option)}\n")
            lignes.append("\\end{itemize}\n")
        elif item.type != "fiche_revision" and version == "etudiant":
            lignes.append("\\vspace{3cm}\n")
        if version == "enseignant" and item.type != "fiche_revision":
            if item.bonne_reponse:
                lignes.append(f"\\textbf{{Bonne réponse :}} {item.bonne_reponse}\n")
            if item.reponse_attendue:
                lignes.append(f"\\textbf{{Réponse attendue :}} {echapper_latex(item.reponse_attendue)}\n")
            if item.explication:
                lignes.append(f"\\textbf{{Explication :}} {echapper_latex(item.explication)}\n")
            if item.code_solution:
                lignes.append("\\begin{lstlisting}\n" + item.code_solution + "\n\\end{lstlisting}\n")
        lignes.append("")
    lignes.append("\\end{document}\n")
    return "\n".join(lignes)
