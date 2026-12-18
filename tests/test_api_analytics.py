"""Lot 15.3 : sessions de passation par l'API."""

import json

import pytest

from database.connection import connect
from tests.test_api_contents import banque  # noqa: F401 (fixture)

QCM = "QCM-7314016d06cf"  # bonne réponse : B
PRATIQUE = "EX-c4072814c0c3"  # réponse : 30


@pytest.fixture
def enseignant(banque, connexion):  # noqa: F811
    return connexion("enseignant")


def importer(client, lignes, **params):
    corps = "participant;item;reponse\n" + "\n".join(lignes) + "\n"
    return client.post("/api/analytics/sessions", params={"titre": "Essai", **params},
                       content=corps.encode(), headers={"Content-Type": "text/csv"})


def test_reserve_aux_enseignants(banque, connexion):  # noqa: F811
    assert importer(banque, [f"E1;{QCM};B"]).status_code == 401
    auteur = connexion("auteur")
    assert importer(auteur, [f"E1;{QCM};B"]).status_code == 403
    assert auteur.get("/api/analytics/sessions").status_code == 403
    assert auteur.post("/api/analytics/demonstration").status_code == 403


def test_permutation_ramenee_a_l_original(enseignant):
    with connect(enseignant.app.state.settings.db_path) as c:
        ligne = c.execute("SELECT * FROM variants WHERE variant_type='option_shuffle' "
                          "AND original_id=?", (QCM,)).fetchone()
    charge = json.loads(ligne["payload_json"])
    bonne = charge["content"]["content"]["correct_answer"]
    reponse = importer(enseignant, [f"E1;{QCM};B", f"E2;{ligne['variant_id']};{bonne}", f"E3;{QCM};A"])
    assert reponse.status_code == 201, reponse.text
    session = reponse.json()
    assert [i["item"] for i in session["items"]] == [QCM]
    assert session["items"][0]["p"] == pytest.approx(2 / 3)
    assert session["items"][0]["reponses"] == 3


def test_numerique_rejets_et_pseudonymes(enseignant):
    reponse = importer(enseignant, [
        f"SECRET-1;{PRATIQUE};30,0", f"SECRET-2;{PRATIQUE};31", "E3;INCONNU;A",
        f"E3;{QCM};Z", "E3;EX-11a711b3e5b9;texte", f"E4;{QCM};"])
    session = reponse.json()
    assert {i["item"]: i["p"] for i in session["items"]} == {PRATIQUE: 0.5, QCM: None}
    assert [r["raison"] for r in session["rejets"]] == [
        "item inconnu", "réponse hors A à D", "question ouverte, non corrigeable automatiquement"]
    with connect(enseignant.app.state.settings.db_path) as c:
        contenu = "\n".join(c.iterdump())
    assert "SECRET-1" not in contenu
    assert any("30 participants" in a for a in session["avertissements"])


def test_fichier_personnel_refuse(enseignant):
    r = enseignant.post("/api/analytics/sessions", params={"titre": "x"},
                        content=b"participant;item;reponse;email\nE;Q;A;m\n")
    assert r.status_code == 422 and r.json()["code"] == "fichier_refuse"
    assert enseignant.get("/api/analytics/sessions").json() == []


def test_aucune_reponse_exploitable(enseignant):
    r = importer(enseignant, ["E1;INCONNU;A"])
    assert r.status_code == 422 and r.json()["code"] == "aucune_reponse"


def test_demonstration_marquee_synthetique(enseignant):
    r = enseignant.post("/api/analytics/demonstration", params={"participants": 60, "graine": 3})
    assert r.status_code == 201, r.text
    session = r.json()
    assert session["synthetique"] is True and session["participants"] == 60
    assert sum(n["effectif"] for n in session["distribution"]) == 60
    assert session["comparaison"]["effectif"] >= 3
    assert all(0 <= i["p"] <= 1 for i in session["items"])
    relu = enseignant.get(f"/api/analytics/sessions/{session['session_id']}").json()
    assert relu == session
    assert enseignant.get("/api/analytics/sessions").json()[0]["synthetique"] is True


def test_session_inconnue(enseignant):
    assert enseignant.get("/api/analytics/sessions/PAS-x").status_code == 404
