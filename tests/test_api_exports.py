"""Lot 14.6 : route d'export, droits et journal."""

import io
import json

import pytest
from lxml import etree

from database.connection import connect
from tests.conftest import connecter, creer_compte
from tests.test_api_contents import banque  # noqa: F401 (fixture)

QCM = "QCM-7314016d06cf"
PRATIQUE = "EX-c4072814c0c3"


def approuver(client, *identifiants):
    """Approbation posée directement en base : le test porte sur l'export."""
    with connect(client.app.state.settings.db_path) as connexion:
        for identifiant in identifiants:
            connexion.execute(
                "UPDATE contents SET status = 'approved' WHERE content_id = ?", (identifiant,)
            )
            connexion.execute(
                "UPDATE variants SET status = 'approved' WHERE variant_id = ?", (identifiant,)
            )


def premiere_permutation(client):
    with connect(client.app.state.settings.db_path) as connexion:
        return connexion.execute(
            "SELECT variant_id FROM variants WHERE variant_type = 'option_shuffle' "
            "AND original_id = ? ORDER BY variant_id", (QCM,)
        ).fetchone()[0]


def exporter(client, **corps):
    return client.post("/api/exports", json={
        "format": "docx", "version": "etudiant", "contenus": [QCM], **corps
    })


@pytest.fixture
def enseignant(banque, connexion):  # noqa: F811
    return connexion("enseignant")


@pytest.fixture
def auteur(banque, connexion):  # noqa: F811
    return connexion("auteur")


def test_export_sans_connexion_refuse(banque):  # noqa: F811
    assert exporter(banque).status_code == 401


def test_contenu_non_approuve_refuse_sans_brouillon(enseignant):
    reponse = exporter(enseignant)
    assert reponse.status_code == 409
    assert reponse.json()["code"] == "contenus_non_approuves"
    assert QCM in reponse.json()["message"]


def test_brouillon_exporte_avec_mention(enseignant):
    reponse = exporter(enseignant, format="latex", brouillon=True)
    assert reponse.status_code == 200
    assert "BROUILLON, NON VALIDÉ" in reponse.text


@pytest.mark.parametrize("format_, type_, extension", [
    ("moodle_xml", "application/xml", ".xml"),
    ("gift", "text/plain", ".gift.txt"),
    ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".docx"),
    ("latex", "application/x-tex", ".tex"),
])
def test_quatre_formats(enseignant, format_, type_, extension):
    approuver(enseignant, QCM, PRATIQUE)
    reponse = exporter(enseignant, format=format_, version="enseignant", contenus=[QCM, PRATIQUE])
    assert reponse.status_code == 200, reponse.text
    assert reponse.headers["content-type"].startswith(type_)
    disposition = reponse.headers["content-disposition"]
    assert disposition.startswith("attachment;") and disposition.endswith(extension + '"')


def test_variante_exportee(enseignant):
    variante = premiere_permutation(enseignant)
    approuver(enseignant, variante)
    reponse = exporter(enseignant, format="moodle_xml", version="enseignant", contenus=[variante])
    assert reponse.status_code == 200
    racine = etree.parse(io.BytesIO(reponse.content)).getroot()
    assert racine.find("question[@type='multichoice']/idnumber").text == variante


def test_contenu_inconnu(enseignant):
    reponse = exporter(enseignant, contenus=["QCM-inexistant"], brouillon=True)
    assert reponse.status_code == 404
    assert reponse.json()["code"] == "contenu_introuvable"


@pytest.mark.parametrize("corps", [
    {"format": "moodle_xml"}, {"format": "gift"}, {"version": "enseignant"},
])
def test_corriges_reserves_aux_enseignants(auteur, corps):
    approuver(auteur, QCM)
    reponse = exporter(auteur, **corps)
    assert reponse.status_code == 403
    assert reponse.json()["code"] == "corriges_reserves"


def test_auteur_exporte_la_version_etudiant(auteur):
    approuver(auteur, QCM)
    reponse = exporter(auteur, format="latex")
    assert reponse.status_code == 200
    assert "Une variable en Python associe" not in reponse.text  # explication


@pytest.mark.parametrize("corps", [
    {"contenus": []}, {"contenus": ["x"] * 501}, {"format": "pdf"},
    {"version": "parent"}, {"categorie": "a" * 101}, {"inconnu": 1},
])
def test_demande_invalide(enseignant, corps):
    assert exporter(enseignant, **corps).status_code == 422


def test_journal_des_exports(enseignant):
    approuver(enseignant, QCM)
    assert exporter(enseignant, format="gift", contenus=[QCM, QCM]).status_code == 200
    journal = enseignant.get("/api/exports").json()
    assert len(journal) == 1
    entree = journal[0]
    assert entree["format"] == "gift" and entree["contenus"] == [QCM]
    assert entree["utilisateur"] == "enseignant1" and entree["cree_le"] > 0


def test_un_auteur_ne_voit_que_ses_exports(banque, connexion):  # noqa: F811
    client = connexion("enseignant")
    approuver(client, QCM)
    assert exporter(client, format="gift").status_code == 200
    creer_compte(client, "auteur2", "auteur")
    assert connecter(client, "auteur2").status_code == 200
    assert exporter(client, format="docx").status_code == 200
    journal = client.get("/api/exports").json()
    assert [e["format"] for e in journal] == ["docx"]
    assert json.dumps(journal).count("enseignant1") == 0
