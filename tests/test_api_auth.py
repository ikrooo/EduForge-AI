"""Comptes, sessions et roles (lot 13.2)."""

import hashlib
import re
import sqlite3

import pytest

from fastapi import Depends

from tests.conftest import MOT_DE_PASSE, connecter, creer_compte


ORIGINE = "http://localhost:5173"
PUBLIQUES = {"/api/health", "/api/auth/login"}
HUIT_HEURES = 8 * 3600


def avancer(client, secondes):

    heure = client.app.state.horloge()
    client.app.state.horloge = lambda: heure + secondes


# --- Routes protegees ---

def test_route_protegee_sans_session(client):

    chemins = client.app.openapi()["paths"]

    # Garde-fou : le parcours voit bien les routes des routeurs inclus.
    assert "/api/auth/me" in chemins

    for chemin, operations in chemins.items():

        if chemin in PUBLIQUES:
            continue

        url = re.sub(r"\{[^}]+\}", "x", chemin)

        for methode in operations:

            r = client.request(methode.upper(), url)

            assert r.status_code == 401, (methode, chemin)
            assert r.json()["code"] == "non_authentifie"


def test_aucun_compte_par_defaut(client):

    assert client.app.state.store.count_users() == 0


def test_connexion_et_profil(client):

    creer_compte(client, "prof", "enseignant")

    r = connecter(client, "Prof ")

    assert r.status_code == 200
    assert r.json()["username"] == "prof"
    assert r.json()["role"] == "enseignant"
    assert "password" not in r.text

    moi = client.get("/api/auth/me").json()

    assert moi == r.json()
    assert set(moi) == {"user_id", "username", "display_name", "role"}


def test_identifiants_incorrects_sans_indice(client):

    creer_compte(client, "prof", "enseignant")

    inconnu = connecter(client, "personne")
    mauvais = connecter(client, "prof", "mauvais-mot-de-passe")

    assert inconnu.status_code == mauvais.status_code == 401
    assert inconnu.json() == mauvais.json() == {
        "code": "identifiants_incorrects",
        "message": "Identifiant ou mot de passe incorrect."
    }


def test_compte_desactive(client):

    compte = creer_compte(client, "ancien", "auteur")
    assert connecter(client, "ancien").status_code == 200

    client.app.state.store.set_active(compte.user_id, False)

    assert client.get("/api/auth/me").status_code == 401
    assert connecter(client, "ancien").status_code == 401


# --- Roles ---

def route_reservee(client):

    from backend.security import require_role

    @client.app.post(
        "/api/essai-validation",
        dependencies=[Depends(require_role("enseignant", "admin"))]
    )
    def essai():
        return {"ok": True}


def test_auteur_ne_peut_pas_valider(client, connexion):

    route_reservee(client)
    connexion("auteur")

    r = client.post("/api/essai-validation")

    assert r.status_code == 403
    assert r.json()["code"] == "droits_insuffisants"


@pytest.mark.parametrize("role", ["enseignant", "admin"])
def test_enseignant_et_admin_peuvent_valider(client, connexion, role):

    route_reservee(client)
    connexion(role)

    assert client.post("/api/essai-validation").json() == {"ok": True}


def test_role_inconnu_refuse(client):

    with pytest.raises(ValueError):
        creer_compte(client, "x", "etudiant")


# --- Session ---

def test_cookie_session(client):

    creer_compte(client, "prof", "enseignant")

    cookie = connecter(client, "prof").headers["set-cookie"]

    assert cookie.startswith("eduforge_session=")
    assert "HttpOnly" in cookie
    assert "SameSite=strict" in cookie or "SameSite=Strict" in cookie
    assert "Path=/" in cookie
    assert "Max-Age=28800" in cookie


def test_session_expiree(client, connexion):

    connexion("auteur")

    avancer(client, HUIT_HEURES - 1)
    assert client.get("/api/auth/me").status_code == 200

    avancer(client, HUIT_HEURES + 1)
    assert client.get("/api/auth/me").status_code == 401


def test_deconnexion(client, connexion):

    connexion("auteur")
    jeton = client.cookies["eduforge_session"]

    r = client.post("/api/auth/logout")

    assert r.status_code == 204
    assert "eduforge_session=" in r.headers["set-cookie"]

    # Meme en renvoyant l'ancien jeton, la session n'existe plus.
    client.cookies.set("eduforge_session", jeton)
    assert client.get("/api/auth/me").status_code == 401


def test_jeton_falsifie(client, connexion):

    connexion("auteur")

    # Remplace le vrai jeton : sinon les deux seraient envoyes.
    client.cookies.clear()
    client.cookies.set("eduforge_session", "a" * 43)

    assert client.get("/api/auth/me").status_code == 401


# --- Tentatives ---

def test_limite_tentatives(client):

    creer_compte(client, "prof", "enseignant")

    for _ in range(5):
        assert connecter(client, "prof", "faux").status_code == 401

    # Sixieme essai en 5 minutes : refuse, meme avec le bon mot de passe.
    r = connecter(client, "prof")

    assert r.status_code == 429
    assert r.json()["code"] == "trop_de_tentatives"
    assert int(r.headers["retry-after"]) > 0

    avancer(client, 301)
    assert connecter(client, "prof").status_code == 200


def test_limite_par_compte_insensible_a_la_casse(client):

    creer_compte(client, "prof", "enseignant")

    for nom in ["prof", "PROF", "Prof", " prof", "pRoF"]:
        connecter(client, nom, "faux")

    assert connecter(client, "prof").status_code == 429


# --- Origine ---

def test_origine_exigee(client, connexion):

    connexion("auteur")

    r = client.post(
        "/api/auth/logout", headers={"Origin": "http://evil.test"}
    )

    assert r.status_code == 403
    assert r.json()["code"] == "origine_refusee"
    assert client.get("/api/auth/me").status_code == 200


@pytest.mark.parametrize("entetes", [
    {"Origin": ORIGINE},
    {"Origin": "http://testserver"},
    {},
])
def test_origines_acceptees(client, connexion, entetes):

    connexion("auteur")

    assert client.post(
        "/api/auth/logout", headers=entetes
    ).status_code == 204


def test_connexion_depuis_un_site_etranger(client):

    creer_compte(client, "prof", "enseignant")

    r = client.post(
        "/api/auth/login",
        json={"username": "prof", "password": MOT_DE_PASSE},
        headers={"Origin": "http://evil.test"}
    )

    assert r.status_code == 403


# --- Stockage ---

def lire_base(client):

    return client.app.state.settings.db_path.read_bytes()


def test_mot_de_passe_non_stocke(client):

    creer_compte(client, "prof", "enseignant")

    with sqlite3.connect(client.app.state.settings.db_path) as base:
        empreintes = [
            ligne[0] for ligne in base.execute(
                "SELECT password_hash FROM users"
            )
        ]

    assert len(empreintes) == 1
    assert empreintes[0].startswith("$argon2id$")
    assert MOT_DE_PASSE.encode() not in lire_base(client)


def test_jeton_non_stocke(client, connexion):

    connexion("auteur")
    jeton = client.cookies["eduforge_session"]

    assert jeton.encode() not in lire_base(client)
    assert hashlib.sha256(jeton.encode()).hexdigest().encode() in (
        lire_base(client)
    )


def test_journal_des_connexions(client):

    creer_compte(client, "prof", "enseignant")
    connecter(client, "prof", "faux")
    connecter(client, "prof")
    client.post("/api/auth/logout")

    actions = [
        ligne["action"]
        for ligne in client.app.state.store.audit_entries()
    ]

    assert actions == [
        "compte_cree", "connexion_refusee", "connexion", "deconnexion"
    ]


# --- Creation de compte en ligne de commande ---

def saisies(*valeurs):

    reste = list(valeurs)
    return lambda invite: reste.pop(0)


def lancer_creation(tmp_path, *arguments, saisie):

    from backend.create_user import main

    return main(
        ["--base", str(tmp_path / "cli.db"), *arguments],
        saisir=saisie
    )


def test_creation_de_compte(tmp_path, capsys):

    from backend.store import Store

    code = lancer_creation(
        tmp_path, "prof", "--nom", "Mme Prof", "--role", "enseignant",
        saisie=saisies(MOT_DE_PASSE, MOT_DE_PASSE)
    )

    assert code == 0
    assert MOT_DE_PASSE not in capsys.readouterr().out
    assert Store(tmp_path / "cli.db").authenticate(
        "prof", MOT_DE_PASSE
    ).role == "enseignant"


@pytest.mark.parametrize("premier, second, message", [
    ("court", "court", "12 caractères"),
    (MOT_DE_PASSE, MOT_DE_PASSE + "x", "ne correspondent pas"),
])
def test_creation_refuse_mot_de_passe(
    tmp_path, capsys, premier, second, message
):

    code = lancer_creation(
        tmp_path, "prof", "--role", "auteur",
        saisie=saisies(premier, second)
    )

    assert code == 1
    assert message in capsys.readouterr().err


def test_creation_refuse_un_doublon(tmp_path, capsys):

    for _ in range(2):
        code = lancer_creation(
            tmp_path, "prof", "--role", "auteur",
            saisie=saisies(MOT_DE_PASSE, MOT_DE_PASSE)
        )

    assert code == 1
    assert "existe déjà" in capsys.readouterr().err
