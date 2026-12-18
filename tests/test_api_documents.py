"""Import et extraction des supports de cours (lot 13.3)."""

import hashlib
import io
import json
import time
import zipfile

import pymupdf
import pytest

from pptx import Presentation
from pptx.util import Inches

from config import COURSES_DIR
from database.repository import QuestionBank
from tools.chunker import chunk_document
from tools.document_loader import load_document


TEXTE = "Une boucle for parcourt une séquence élément par élément."


# --- Fabrication des fichiers de test ---

def pdf(*pages, **options):

    document = pymupdf.open()

    for texte in pages:
        document.new_page().insert_text((72, 72), texte)

    tampon = io.BytesIO()
    document.save(tampon, **options)

    return tampon.getvalue()


def pptx(groupe=False):

    presentation = Presentation()
    diapositive = presentation.slides.add_slide(
        presentation.slide_layouts[6]
    )
    zone = diapositive.shapes.add_textbox(
        Inches(1), Inches(1), Inches(4), Inches(1)
    )
    zone.text_frame.text = TEXTE

    if groupe:
        ensemble = diapositive.shapes.add_group_shape()
        ensemble.shapes.add_textbox(
            Inches(1), Inches(3), Inches(4), Inches(1)
        ).text_frame.text = "Texte placé dans un groupe"

    tampon = io.BytesIO()
    presentation.save(tampon)

    return tampon.getvalue()


def envoyer(client, contenu, nom="cours.pdf", droits=True):

    return client.post(
        "/api/documents",
        params={"nom": nom, "droits_confirmes": str(droits).lower()},
        content=contenu,
        headers={"Content-Type": "application/octet-stream"}
    )


def fichiers_deposes(client):

    dossier = client.app.state.settings.upload_dir

    return sorted(
        p.name for p in dossier.rglob("*") if p.is_file()
    ) if dossier.exists() else []


@pytest.fixture
def auteur(connexion):

    return connexion("auteur")


# --- Import nominal ---

def test_import_pdf(auteur):

    contenu = pdf(TEXTE, "Deuxième page.")

    r = envoyer(auteur, contenu)

    assert r.status_code == 201
    corps = r.json()
    empreinte = hashlib.sha256(contenu).hexdigest()

    assert corps["document_id"] == "DOC-" + empreinte[:16]
    assert corps["nom"] == "cours.pdf"
    assert corps["format"] == "pdf"
    assert corps["sections"] == 2
    assert corps["deja_importe"] is False
    assert fichiers_deposes(auteur) == [f"{empreinte}.pdf"]

    detail = auteur.get(f"/api/documents/{corps['document_id']}")

    assert detail.status_code == 200
    assert detail.json()["contenu"][0]["texte"] == TEXTE
    assert detail.json()["contenu"][0]["type"] == "page"

    liste = auteur.get("/api/documents").json()

    assert [d["document_id"] for d in liste] == [corps["document_id"]]


def test_import_pptx(auteur):

    r = envoyer(auteur, pptx(), "diapos.PPTX")

    assert r.status_code == 201
    assert r.json()["format"] == "pptx"


def test_document_inconnu(auteur):

    r = auteur.get("/api/documents/DOC-0000000000000000")

    assert r.status_code == 404
    assert r.json()["code"] == "document_introuvable"


def test_journal_de_l_import(auteur):

    document_id = envoyer(auteur, pdf(TEXTE)).json()["document_id"]

    dernier = auteur.app.state.store.audit_entries()[-1]

    assert dernier["action"] == "document_importe"
    assert dernier["target"] == document_id


# --- Refus ---

def test_fichier_trop_gros(auteur):

    limite = auteur.app.state.settings.max_upload_mb * 1024 * 1024
    contenu = b"%PDF-1.7\n" + b"0" * limite

    r = envoyer(auteur, contenu)

    assert r.status_code == 413
    assert r.json()["code"] == "fichier_trop_gros"
    assert fichiers_deposes(auteur) == []


def test_fichier_trop_gros_sans_longueur_annoncee(auteur):

    limite = auteur.app.state.settings.max_upload_mb * 1024 * 1024

    def morceaux():
        yield b"%PDF-1.7\n"
        for _ in range(limite // (1024 * 1024) + 1):
            yield b"0" * (1024 * 1024)

    r = envoyer(auteur, morceaux())

    assert r.status_code == 413
    assert fichiers_deposes(auteur) == []


def test_extension_mensongere(auteur):

    r = envoyer(auteur, pptx(), "cours.pdf")

    assert r.status_code == 415
    assert r.json()["code"] == "format_non_pris_en_charge"
    assert fichiers_deposes(auteur) == []


@pytest.mark.parametrize("nom", ["notes.txt", "cours", "script.py"])
def test_extension_refusee(auteur, nom):

    assert envoyer(auteur, pdf(TEXTE), nom).status_code == 415


def test_zip_quelconque_nomme_pptx(auteur):

    tampon = io.BytesIO()

    with zipfile.ZipFile(tampon, "w") as archive:
        archive.writestr("lisezmoi.txt", "pas une présentation")

    assert envoyer(auteur, tampon.getvalue(), "x.pptx").status_code == 415


@pytest.mark.parametrize("nom", [
    "../../config.py", "../../cours.pdf", "..\\..\\cours.pdf",
    "/etc/cours.pdf", "C:\\Windows\\cours.pdf"
])
def test_nom_avec_traversee(auteur, tmp_path, nom):

    r = envoyer(auteur, pdf(TEXTE), nom)
    dossier = auteur.app.state.settings.upload_dir

    if nom.endswith(".pdf"):
        assert r.status_code == 201
        assert r.json()["nom"] == "cours.pdf"
    else:
        assert r.status_code == 415

    # Rien n'est ecrit hors du dossier des depots.
    hors_depot = [
        p for p in tmp_path.rglob("*")
        if p.is_file() and dossier not in p.parents
        and p.name not in {"test.db", "test.db-wal", "test.db-shm"}
        # Verrou de presence de la file des taches (lot 13.5).
        and p.parent.name != "test.db.taches"
    ]

    assert hors_depot == []


def test_zip_bombe(auteur, monkeypatch):

    import backend.services.extraction as extraction

    def interdit(*args, **kwargs):
        raise AssertionError("l'extraction ne doit pas commencer")

    monkeypatch.setattr(extraction, "extraire", interdit)

    tampon = io.BytesIO()

    with zipfile.ZipFile(
        tampon, "w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("ppt/presentation.xml", "<p/>")
        with archive.open("ppt/media/zeros.bin", "w") as entree:
            for _ in range(210):
                entree.write(bytes(1024 * 1024))

    debut = time.monotonic()
    r = envoyer(auteur, tampon.getvalue(), "bombe.pptx")

    assert r.status_code == 413
    assert r.json()["code"] == "document_trop_volumineux"
    assert time.monotonic() - debut < 10
    assert fichiers_deposes(auteur) == []


def test_trop_de_pages(auteur):

    r = envoyer(auteur, pdf(*["page"] * 201))

    assert r.status_code == 413
    assert r.json()["code"] == "trop_de_pages"
    assert fichiers_deposes(auteur) == []


def test_pdf_chiffre(auteur):

    contenu = pdf(
        TEXTE, encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="secret", owner_pw="secret-proprietaire"
    )

    r = envoyer(auteur, contenu)

    assert r.status_code == 422
    assert r.json()["code"] == "pdf_protege"
    assert fichiers_deposes(auteur) == []


def test_pdf_sans_texte(auteur):

    r = envoyer(auteur, pdf(""))

    assert r.status_code == 422
    assert r.json()["code"] == "aucun_texte"
    assert "OCR non pris en charge" in r.json()["message"]
    assert fichiers_deposes(auteur) == []


def test_pdf_corrompu(auteur):

    r = envoyer(auteur, b"%PDF-1.7\nceci n'est pas un PDF")

    assert r.status_code == 422
    assert r.json()["code"] == "fichier_illisible"


def test_droits_non_confirmes(auteur):

    r = envoyer(auteur, pdf(TEXTE), droits=False)

    assert r.status_code == 422
    assert r.json()["code"] == "droits_non_confirmes"
    assert fichiers_deposes(auteur) == []


def test_meme_fichier_deux_fois(auteur, monkeypatch):

    import backend.services.extraction as extraction

    contenu = pdf(TEXTE)

    premier = envoyer(auteur, contenu, "a.pdf")

    def interdit(*args, **kwargs):
        raise AssertionError("deja importe : pas de nouvelle extraction")

    monkeypatch.setattr(extraction, "extraire", interdit)
    second = envoyer(auteur, contenu, "b.pdf")

    assert premier.status_code == 201
    assert second.status_code == 200
    assert second.json()["deja_importe"] is True
    assert second.json()["document_id"] == premier.json()["document_id"]
    assert second.json()["nom"] == "a.pdf"
    assert len(fichiers_deposes(auteur)) == 1
    assert len(auteur.get("/api/documents").json()) == 1


def test_isolation_indisponible(auteur, monkeypatch):

    import backend.services.extraction as extraction

    monkeypatch.setattr(extraction, "PRLIMIT", "/inexistant/prlimit")

    r = envoyer(auteur, pdf(TEXTE))

    assert r.status_code == 503
    assert r.json()["code"] == "isolation_indisponible"
    assert fichiers_deposes(auteur) == []


# --- Extraction ---

def test_pptx_formes_groupees(tmp_path):

    chemin = tmp_path / "groupe.pptx"
    chemin.write_bytes(pptx(groupe=True))

    assert "Texte placé dans un groupe" in (
        load_document(chemin)["full_text"]
    )


def pdf_de_code(tmp_path, espaces):

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "def carre(x):", fontname="cour")

    if espaces:
        page.insert_text((72, 86), "    print(x * x)", fontname="cour")
    else:
        # Retrait par la position, sans caractere espace.
        page.insert_text(
            (72 + 4 * 11 * 0.6, 86), "print(x * x)", fontname="cour"
        )

    chemin = tmp_path / "code.pdf"
    document.save(chemin)

    return chemin


@pytest.mark.parametrize("espaces", [True, False])
def test_indentation_conservee(tmp_path, espaces):

    chemin = pdf_de_code(tmp_path, espaces)

    document = load_document(chemin, preserve_layout=True)
    passages = chunk_document(document, preserve_layout=True)

    assert "\n    print(" in document["full_text"]
    assert "\n    print(" in passages[0]["text"]

    # Par defaut, comportement d'origine : espaces reduits.
    assert "\n    print(" not in load_document(chemin)["full_text"]


EMPREINTES_ACTUELLES = {
    "cours_reel.pdf": ("ee29f70aca2a0f2c", "97217f52c7e5d56c"),
    "cours_test_python.pdf": ("096d152a5258e510", "78c3eb3fda083664"),
    "cours_test_ia.pptx": ("0fe601c49d455544", "6f48d0fb1a29c8d7"),
}


@pytest.mark.parametrize("nom", sorted(EMPREINTES_ACTUELLES))
def test_sortie_par_defaut_inchangee(nom):

    def empreinte(objet):
        return hashlib.sha256(json.dumps(
            objet, ensure_ascii=False, sort_keys=True
        ).encode()).hexdigest()[:16]

    document = load_document(COURSES_DIR / nom)

    assert (
        empreinte(document), empreinte(chunk_document(document))
    ) == EMPREINTES_ACTUELLES[nom]


# --- Relecture du lot 13.3 ---

def pdf_endommage():
    """Page 1 au flux compresse illisible, page 2 normale."""

    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Page abimee")
    document.new_page().insert_text((72, 72), TEXTE)

    xref = document[0].get_contents()[0]
    document.update_stream(xref, b"pas du zlib" * 8, compress=False)
    document.xref_set_key(xref, "Filter", "/FlateDecode")

    tampon = io.BytesIO()
    document.save(tampon)

    return tampon.getvalue()


def test_pdf_avec_un_flux_endommage(auteur):
    """MuPDF ecrit ses erreurs sur la sortie : le resultat doit rester lisible."""

    r = envoyer(auteur, pdf_endommage())

    assert r.status_code == 201, r.text

    detail = auteur.get(f"/api/documents/{r.json()['document_id']}")

    assert TEXTE in str(detail.json()["contenu"])


@pytest.mark.parametrize("code, statut, erreur", [
    ("import sys; sys.stderr.write('boom'); sys.exit(3)",
     422, "fichier_illisible"),
    ("raise MemoryError", 413, "document_trop_volumineux"),
    ("print('pas du JSON')", 422, "fichier_illisible"),
    ("import sys; sys.stderr.write('prlimit: echec'); sys.exit(1)",
     503, "isolation_indisponible"),
])
def test_echec_du_processus_d_extraction(
    auteur, monkeypatch, code, statut, erreur
):

    import sys

    import backend.services.extraction as extraction

    monkeypatch.setattr(extraction, "PROGRAMME", [sys.executable, "-c", code])

    r = envoyer(auteur, pdf(TEXTE))

    assert r.status_code == statut
    assert r.json()["code"] == erreur
    assert fichiers_deposes(auteur) == []


def test_document_sans_texte_enregistre_reextrait(auteur):
    """Document present sans son texte (import interrompu) : repris."""

    contenu = pdf(TEXTE)
    document_id = "DOC-" + hashlib.sha256(contenu).hexdigest()[:16]

    QuestionBank(auteur.app.state.settings.db_path).add_document(
        document_id, "ancien.pdf", "pdf"
    )

    r = envoyer(auteur, contenu)

    assert r.status_code == 201
    assert auteur.get(
        f"/api/documents/{document_id}"
    ).json()["contenu"][0]["texte"] == TEXTE


def test_echec_d_enregistrement_ne_laisse_rien(auteur, monkeypatch):

    from backend.store import Store

    def panne(*args, **kwargs):
        raise RuntimeError("panne simulee")

    monkeypatch.setattr(Store, "enregistrer_document", panne)

    r = envoyer(auteur, pdf(TEXTE))

    assert r.status_code == 500
    assert fichiers_deposes(auteur) == []
    assert auteur.get("/api/documents").json() == []


def test_envoi_trop_lent(tmp_path):

    import anyio

    from backend.errors import ErreurAPI
    from backend.services.extraction import recevoir_async

    async def flux_lent():
        yield b"%PDF-1.7"
        await anyio.sleep(1)
        yield b"suite"

    async def essai():
        with pytest.raises(ErreurAPI) as erreur:
            await recevoir_async(
                flux_lent(), tmp_path, ".pdf", 1024, delai=0.1
            )
        return erreur.value

    erreur = anyio.run(essai)

    assert erreur.statut == 408
    assert erreur.code == "envoi_trop_lent"
    assert list(tmp_path.iterdir()) == []


def test_import_asynchrone():
    """Un envoi lent n'occupe pas un des fils d'execution de l'API."""

    import inspect

    from backend.routers.documents import importer

    assert inspect.iscoroutinefunction(importer)


def test_nom_tres_long(auteur):

    r = envoyer(auteur, pdf(TEXTE), "a" * 300 + ".pdf")

    assert r.status_code == 201
    assert r.json()["nom"].endswith(".pdf")
    assert len(r.json()["nom"]) <= 200
