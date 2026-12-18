"""Banque, verification et validation par l'API (lot 13.4)."""

import pytest

from database.importer import import_existing_results
from database.repository import QuestionBank
from tools.verification_schemas import ScientificVerificationReport


QCM_SAIN = "QCM-7314016d06cf"
QCM_DEFECTUEUX = "QCM-1dfad8555cb8"
PRATIQUE = "EX-c4072814c0c3"
FICHE = "SUM-b4177e766f9c"
COMMENTAIRE_LONG = "Relu ligne à ligne, résultat confirmé à la main."


@pytest.fixture
def banque(client):

    import_existing_results(QuestionBank(client.app.state.settings.db_path))

    return client


@pytest.fixture
def enseignant(banque, connexion):

    return connexion("enseignant")


def simuler_verification(monkeypatch, statut):
    """Rapport impose, sans lancer la sandbox."""

    import backend.services.bank as service

    def verification(item, limits=None):
        # Sans validation : un vrai « verified » exige une preuve.
        return ScientificVerificationReport.model_construct(
            content_id=getattr(item, "question_id", None)
            or item.summary_id,
            method="none", status=statut,
            explanation=f"Rapport simulé : {statut}."
        )

    monkeypatch.setattr(service, "verify_content", verification)


def verifier(client, identifiant):

    return client.post(f"/api/contents/{identifiant}/verification")


def valider(client, identifiant, statut="approved", **options):

    return client.post(f"/api/contents/{identifiant}/review", json={
        "statut": statut,
        "commentaire": options.pop("commentaire", "Conforme."),
        **options
    })


def statut_sql(client, identifiant):

    r = client.get(f"/api/contents/{identifiant}")

    assert r.status_code == 200, r.text

    return r.json()["statut"]


# --- Consultation ---

def test_liste_et_filtres(enseignant):

    tous = enseignant.get("/api/contents").json()
    qcm = enseignant.get("/api/contents", params={"type": "qcm"}).json()

    assert len(tous) == 6
    assert {c["content_id"] for c in qcm} == {
        QCM_SAIN, QCM_DEFECTUEUX, "QCM-7f72b0f7e736"
    }
    assert all(c["verification"] is None for c in tous)


def test_filtre_invalide(enseignant):

    r = enseignant.get("/api/contents", params={"type": "roman"})

    assert r.status_code == 422


def test_contenu_inconnu(enseignant):

    r = enseignant.get("/api/contents/QCM-inexistant")

    assert r.status_code == 404
    assert r.json()["code"] == "contenu_introuvable"


def test_statut_unique_expose(enseignant):

    detail = enseignant.get(f"/api/contents/{FICHE}").json()

    assert detail["statut"] == "pending_review"
    assert "status" not in detail["contenu"]


def test_detail_complet(enseignant):

    detail = enseignant.get(f"/api/contents/{QCM_DEFECTUEUX}").json()

    assert detail["contenu"]["content"]["correct_answer"] in "ABCD"
    assert detail["rapport"] is None
    assert detail["rapport_difficulte"]["score"] == 33.5
    assert detail["anomalies_bloquantes"]
    assert detail["historique"] == []


def test_vue_etudiant_sans_corrige(enseignant):

    for identifiant in (QCM_SAIN, PRATIQUE, FICHE):

        vue = enseignant.get(
            f"/api/contents/{identifiant}/etudiant"
        ).json()
        texte = str(vue)

        for cle in (
            "correct_answer", "expected_answer", "explanation",
            "solution_code", "evidence"
        ):
            assert f"'{cle}'" not in texte, (identifiant, cle)

    vue = enseignant.get(f"/api/contents/{QCM_SAIN}/etudiant").json()

    assert vue["content"]["question"]
    assert vue["content"]["option_a"]


def test_tableau_de_bord(enseignant):

    tableau = enseignant.get("/api/dashboard").json()

    assert tableau["contents"]["pending_review"] == 6
    assert tableau["variants"]["pending_review"] == 27
    assert tableau["approved_items"] == 0


# --- Verification ---

def test_verification_reelle(enseignant):
    """Sandbox reelle : le rapport est enregistre et a jour."""

    r = verifier(enseignant, PRATIQUE)

    assert r.status_code == 200
    rapport = r.json()
    assert rapport["statut"] in {
        "verified", "incorrect", "ambiguous", "not_applicable",
        "not_verifiable", "requires_human_review"
    }
    assert rapport["a_jour"] is True

    detail = enseignant.get(f"/api/contents/{PRATIQUE}").json()

    assert detail["rapport"]["report_id"] == rapport["report_id"]
    assert detail["rapport_difficulte"] is not None


def test_auteur_peut_verifier(banque, connexion, monkeypatch):

    simuler_verification(monkeypatch, "verified")
    auteur = connexion("auteur")

    assert verifier(auteur, QCM_SAIN).status_code == 200


# --- Regle d'approbation : une ligne du tableau = un test ---

@pytest.mark.parametrize("statut", ["verified", "not_applicable"])
def test_approbation_permise(enseignant, monkeypatch, statut):

    simuler_verification(monkeypatch, statut)
    verifier(enseignant, QCM_SAIN)

    r = valider(enseignant, QCM_SAIN)

    assert r.status_code == 200
    assert statut_sql(enseignant, QCM_SAIN) == "approved"


@pytest.mark.parametrize("statut", ["not_verifiable", "requires_human_review"])
def test_approbation_forcee(enseignant, monkeypatch, statut):

    simuler_verification(monkeypatch, statut)
    verifier(enseignant, QCM_SAIN)

    sans_forcer = valider(enseignant, QCM_SAIN)
    commentaire_court = valider(
        enseignant, QCM_SAIN, forcer=True, commentaire="Vu."
    )

    assert sans_forcer.status_code == 409
    assert sans_forcer.json()["code"] == "validation_forcee_requise"
    assert commentaire_court.status_code == 409
    assert statut_sql(enseignant, QCM_SAIN) == "pending_review"

    r = valider(
        enseignant, QCM_SAIN, forcer=True, commentaire=COMMENTAIRE_LONG
    )

    assert r.status_code == 200
    assert statut_sql(enseignant, QCM_SAIN) == "approved"

    journal = enseignant.app.state.store.audit_entries()[-1]

    assert journal["action"] == "approbation_forcee"
    assert journal["target"] == QCM_SAIN


@pytest.mark.parametrize("statut", ["incorrect", "ambiguous"])
def test_approbation_refusee(enseignant, monkeypatch, statut):

    simuler_verification(monkeypatch, statut)
    verifier(enseignant, QCM_SAIN)

    r = valider(
        enseignant, QCM_SAIN, forcer=True, commentaire=COMMENTAIRE_LONG
    )

    assert r.status_code == 409
    assert r.json()["code"] == "verification_echouee"
    assert statut_sql(enseignant, QCM_SAIN) == "pending_review"


def test_approbation_sans_rapport(enseignant):

    r = valider(enseignant, QCM_SAIN)

    assert r.status_code == 409
    assert r.json()["code"] == "verification_requise"
    assert "lancer la vérification" in r.json()["message"].lower()


def test_rapport_perime_apres_modification(enseignant, monkeypatch):

    # Seule la fiche n'a pas de variante : elle seule est modifiable.
    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, FICHE)

    contenu = enseignant.get(f"/api/contents/{FICHE}").json()["contenu"]
    contenu["content"]["takeaway"] += " A relire avant le TP."

    modifie = enseignant.put(f"/api/contents/{FICHE}", json=contenu)

    assert modifie.status_code == 200
    assert modifie.json()["rapport"] is None

    r = valider(enseignant, FICHE)

    assert r.status_code == 409
    assert r.json()["code"] == "verification_requise"


def test_rapport_perime_si_empreinte_differente(enseignant, monkeypatch):
    """Rapport d'une autre version du contenu : jamais pris en compte."""

    from database.connection import connect

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, QCM_SAIN)

    with connect(enseignant.app.state.settings.db_path) as base:
        base.execute(
            "UPDATE contents SET fingerprint = 'autre' "
            "WHERE content_id = ?", (QCM_SAIN,)
        )

    assert valider(enseignant, QCM_SAIN).status_code == 409


def test_anomalie_bloquante(enseignant, monkeypatch):
    """QCM-1dfad8555cb8 annonce un programme absent de l'enonce."""

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, QCM_DEFECTUEUX)

    r = valider(
        enseignant, QCM_DEFECTUEUX, forcer=True,
        commentaire=COMMENTAIRE_LONG
    )

    assert r.status_code == 409
    assert r.json()["code"] == "anomalie_bloquante"
    assert statut_sql(enseignant, QCM_DEFECTUEUX) == "pending_review"


def test_rejet_sans_rapport(enseignant):
    """Rejeter ou demander une revision ne demande pas de rapport."""

    assert valider(enseignant, QCM_DEFECTUEUX, "rejected").status_code == 200
    assert statut_sql(enseignant, QCM_DEFECTUEUX) == "rejected"


# --- Autres regles ---

def test_auteur_ne_peut_pas_valider(banque, connexion, monkeypatch):

    simuler_verification(monkeypatch, "verified")
    auteur = connexion("auteur")
    verifier(auteur, QCM_SAIN)

    r = valider(auteur, QCM_SAIN)

    assert r.status_code == 403
    assert statut_sql(auteur, QCM_SAIN) == "pending_review"


def test_relecteur_impose_par_session(enseignant, monkeypatch):

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, QCM_SAIN)

    valider(enseignant, QCM_SAIN, reviewer="Quelqu'un d'autre")

    historique = enseignant.get(
        f"/api/contents/{QCM_SAIN}"
    ).json()["historique"]

    assert [h["reviewer"] for h in historique] == ["enseignant1"]


def test_transition_interdite(enseignant):

    valider(enseignant, QCM_SAIN, "rejected")

    r = valider(enseignant, QCM_SAIN, "needs_revision")

    assert r.status_code == 409
    assert r.json()["code"] == "transition_interdite"


def test_commentaire_obligatoire(enseignant):

    r = valider(enseignant, QCM_SAIN, "rejected", commentaire="   ")

    assert r.status_code == 422


def test_doublon_signale(enseignant):

    from agents.generation_schemas import GeneratedSummary

    fiche = enseignant.get(f"/api/contents/{FICHE}").json()["contenu"]
    variante = {**fiche, "summary_id": "SUM-copie"}
    variante["content"] = {
        **fiche["content"], "takeaway": "Une autre conclusion."
    }
    QuestionBank(enseignant.app.state.settings.db_path).add_content(
        GeneratedSummary.model_validate(variante)
    )

    # Retour au texte de la fiche d'origine : contenu identique.
    r = enseignant.put(
        "/api/contents/SUM-copie", json={**fiche, "summary_id": "SUM-copie"}
    )

    assert r.status_code == 409
    assert r.json()["code"] == "doublon"
    assert FICHE in r.json()["message"]


def test_identifiant_incompatible(enseignant):

    fiche = enseignant.get(f"/api/contents/{FICHE}").json()["contenu"]

    r = enseignant.put(
        f"/api/contents/{FICHE}", json={**fiche, "summary_id": "SUM-x"}
    )

    assert r.status_code == 422


def test_modification_invalide(enseignant):

    contenu = enseignant.get(f"/api/contents/{QCM_SAIN}").json()["contenu"]
    contenu["content"]["correct_answer"] = "Z"

    assert enseignant.put(
        f"/api/contents/{QCM_SAIN}", json=contenu
    ).status_code == 422


def test_modification_d_un_contenu_approuve(enseignant, monkeypatch):

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, FICHE)
    valider(enseignant, FICHE)

    contenu = enseignant.get(f"/api/contents/{FICHE}").json()["contenu"]

    r = enseignant.put(f"/api/contents/{FICHE}", json=contenu)

    assert r.status_code == 409


# --- Variantes ---

def test_variantes_d_un_original(enseignant):

    variantes = enseignant.get(
        "/api/variants", params={"original_id": QCM_SAIN}
    ).json()

    assert variantes
    assert all(v["original_id"] == QCM_SAIN for v in variantes)
    assert "payload" not in variantes[0]


def test_variante_avant_son_original(enseignant):

    variante = enseignant.get(
        "/api/variants", params={"original_id": QCM_SAIN}
    ).json()[0]["variant_id"]

    r = enseignant.post(f"/api/variants/{variante}/review", json={
        "statut": "approved", "commentaire": "Conforme."
    })

    assert r.status_code == 409
    assert r.json()["code"] == "transition_interdite"


def test_variante_apres_son_original(enseignant, monkeypatch):

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, QCM_SAIN)
    valider(enseignant, QCM_SAIN)

    variante = enseignant.get(
        "/api/variants", params={"original_id": QCM_SAIN}
    ).json()[0]["variant_id"]

    r = enseignant.post(f"/api/variants/{variante}/review", json={
        "statut": "approved", "commentaire": "Permutation relue."
    })

    assert r.status_code == 200
    assert enseignant.get(
        f"/api/variants/{variante}"
    ).json()["statut"] == "approved"


def test_vue_etudiant_d_une_variante(enseignant):

    for variante in enseignant.get("/api/variants").json():

        vue = enseignant.get(
            f"/api/variants/{variante['variant_id']}/etudiant"
        )

        assert vue.status_code == 200
        for cle in ("correct_answer", "expected_answer", "explanation",
                    "solution_code", "evidence", "answer"):
            assert f"'{cle}'" not in str(vue.json()), (variante, cle)


# --- Relecture du lot 13.4 ---

def une_variante(client, type_, original=None):

    params = {"type": type_}
    if original:
        params["original_id"] = original

    variantes = client.get("/api/variants", params=params).json()
    assert variantes, (type_, original)

    return variantes[0]


def valider_variante(client, variante, **options):

    return client.post(f"/api/variants/{variante}/review", json={
        "statut": "approved",
        "commentaire": options.pop("commentaire", "Conforme."),
        **options
    })


def approbations_forcees(client, cible):

    return [
        entree for entree in client.app.state.store.audit_entries()
        if entree["action"] == "approbation_forcee"
        and entree["target"] == cible
    ]


def test_variante_numerique_exige_une_approbation_forcee(enseignant):

    variante = une_variante(enseignant, "numeric")["variant_id"]

    r = valider_variante(enseignant, variante)

    assert r.status_code == 409
    assert r.json()["code"] == "validation_forcee_requise"

    r = valider_variante(
        enseignant, variante, forcer=True, commentaire=COMMENTAIRE_LONG
    )

    assert r.status_code == 200
    assert approbations_forcees(enseignant, variante)


def test_variante_semantique_sans_equivalence_demontree(
    enseignant, monkeypatch
):

    variante = une_variante(enseignant, "semantic")
    assert variante["equivalence_demontree"] is False

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, variante["original_id"])
    assert valider(enseignant, variante["original_id"]).status_code == 200

    r = valider_variante(enseignant, variante["variant_id"])

    assert r.status_code == 409
    assert r.json()["code"] == "validation_forcee_requise"

    r = valider_variante(
        enseignant, variante["variant_id"],
        forcer=True, commentaire=COMMENTAIRE_LONG
    )

    assert r.status_code == 200, r.text
    assert approbations_forcees(enseignant, variante["variant_id"])


def test_variante_d_un_original_approuve_de_force(enseignant, monkeypatch):

    simuler_verification(monkeypatch, "not_verifiable")
    verifier(enseignant, QCM_SAIN)
    assert valider(
        enseignant, QCM_SAIN, forcer=True, commentaire=COMMENTAIRE_LONG
    ).status_code == 200

    variante = une_variante(enseignant, "option_shuffle", QCM_SAIN)

    r = valider_variante(enseignant, variante["variant_id"])

    assert r.status_code == 409
    assert r.json()["code"] == "validation_forcee_requise"

    r = valider_variante(
        enseignant, variante["variant_id"],
        forcer=True, commentaire=COMMENTAIRE_LONG
    )

    assert r.status_code == 200
    assert approbations_forcees(enseignant, variante["variant_id"])


def test_variante_dont_l_original_n_a_plus_de_rapport_valable(
    enseignant, monkeypatch
):

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, QCM_SAIN)
    valider(enseignant, QCM_SAIN)

    # Nouvelle verification de l'original, cette fois fausse.
    simuler_verification(monkeypatch, "incorrect")
    verifier(enseignant, QCM_SAIN)

    variante = une_variante(enseignant, "option_shuffle", QCM_SAIN)
    r = valider_variante(enseignant, variante["variant_id"])

    assert r.status_code == 409
    assert r.json()["code"] == "verification_echouee"


def test_reverification_defavorable(enseignant, monkeypatch):

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, QCM_SAIN)
    simuler_verification(monkeypatch, "incorrect")
    verifier(enseignant, QCM_SAIN)

    r = valider(enseignant, QCM_SAIN)

    assert r.status_code == 409
    assert r.json()["code"] == "verification_echouee"


def test_statut_de_rapport_inconnu_refuse(enseignant, monkeypatch):

    simuler_verification(monkeypatch, "inconnu")
    verifier(enseignant, QCM_SAIN)

    r = valider(enseignant, QCM_SAIN)

    assert r.status_code == 409
    assert statut_sql(enseignant, QCM_SAIN) == "pending_review"


def test_modification_pendant_l_approbation(enseignant, monkeypatch):
    """Une modification concurrente ne passe pas entre controle et ecriture."""

    import threading

    import backend.services.bank as service
    from database.management import BankManagement

    simuler_verification(monkeypatch, "verified")
    verifier(enseignant, FICHE)

    contenu = enseignant.get(f"/api/contents/{FICHE}").json()["contenu"]
    contenu["content"]["title"] += " (modifié)"
    banque = QuestionBank(enseignant.app.state.settings.db_path)
    resultats = {}

    def modification():
        try:
            service.modifier(FICHE, contenu, banque)
            resultats["modification"] = 200
        except service.ErreurAPI as erreur:
            resultats["modification"] = erreur.statut

    revue = BankManagement.review

    def revue_ralentie(self, *args, **kwargs):
        fil = threading.Thread(target=modification)
        fil.start()
        fil.join(0.5)
        return revue(self, *args, **kwargs)

    monkeypatch.setattr(BankManagement, "review", revue_ralentie)

    r = valider(enseignant, FICHE)
    monkeypatch.setattr(BankManagement, "review", revue)

    import time
    for _ in range(100):
        if "modification" in resultats:
            break
        time.sleep(0.05)

    assert r.status_code == 200
    assert resultats["modification"] == 409
    detail = enseignant.get(f"/api/contents/{FICHE}").json()
    assert detail["statut"] == "approved"
    assert detail["rapport"] is not None and detail["rapport"]["a_jour"]


def test_statut_imbrique_d_une_variante_masque(enseignant):

    variante = une_variante(enseignant, "option_shuffle", QCM_SAIN)
    contenu = enseignant.get(
        f"/api/variants/{variante['variant_id']}"
    ).json()["contenu"]

    assert "status" not in contenu
    assert "status" not in contenu["content"]


def test_verifications_simultanees_limitees(enseignant, monkeypatch):

    import threading

    import backend.services.bank as service

    entree = threading.Semaphore(0)
    relache = threading.Event()
    verification_reelle = service.verify_content

    def verification_lente(item, limits=None):
        entree.release()
        relache.wait(10)
        return verification_reelle(item)

    monkeypatch.setattr(service, "verify_content", verification_lente)
    reponses = {}

    def lancer(identifiant):
        reponses[identifiant] = verifier(enseignant, identifiant)

    fils = [
        threading.Thread(target=lancer, args=(identifiant,))
        for identifiant in (QCM_SAIN, PRATIQUE)
    ]
    for fil in fils:
        fil.start()
    assert entree.acquire(timeout=10) and entree.acquire(timeout=10)

    meme = verifier(enseignant, QCM_SAIN)
    autre = verifier(enseignant, FICHE)

    relache.set()
    for fil in fils:
        fil.join(30)

    assert meme.status_code == 409
    assert meme.json()["code"] == "verification_en_cours"
    assert autre.status_code == 503
    assert autre.json()["code"] == "serveur_occupe"
    assert {r.status_code for r in reponses.values()} == {200}


def test_source_non_modifiable(enseignant):

    contenu = enseignant.get(f"/api/contents/{FICHE}").json()["contenu"]
    contenu["evidence"] = "Citation inventée."

    r = enseignant.put(f"/api/contents/{FICHE}", json=contenu)

    assert r.status_code == 422
    assert r.json()["code"] == "source_non_modifiable"


def test_champ_trop_long(enseignant):

    contenu = enseignant.get(f"/api/contents/{FICHE}").json()["contenu"]
    contenu["concept"] = "x" * 300

    r = enseignant.put(f"/api/contents/{FICHE}", json=contenu)

    assert r.status_code == 422
    assert r.json()["code"] == "contenu_invalide"


def test_corps_trop_volumineux(enseignant):

    contenu = enseignant.get(f"/api/contents/{FICHE}").json()["contenu"]
    contenu["learning_objective"] = "x" * (2 * 1024 * 1024)

    r = enseignant.put(f"/api/contents/{FICHE}", json=contenu)

    assert r.status_code == 413
    assert r.json()["code"] == "corps_trop_volumineux"
