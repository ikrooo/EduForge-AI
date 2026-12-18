"""Acces aux tables de l'API : comptes, sessions, journal."""

import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time
import uuid

from functools import cache
from pathlib import Path
from typing import Literal

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from pydantic import BaseModel

from database.connection import connect, initialize_database


SCHEMA_API = (
    Path(__file__).resolve().parent.parent
    / "database" / "schema_api.sql"
)

ROLES = ("auteur", "enseignant", "admin")
IDENTIFIANT_VALIDE = re.compile(r"[a-z0-9._-]{2,40}")

hacheur = PasswordHasher()


class User(BaseModel):

    user_id: str
    username: str
    display_name: str
    role: Literal["auteur", "enseignant", "admin"]


class CompteExistant(ValueError):
    pass


def normaliser(username):

    return username.strip().lower()


def empreinte_jeton(jeton):

    return hashlib.sha256(jeton.encode("utf-8")).hexdigest()


@cache
def empreinte_factice():
    """Verifiee pour un compte inconnu : meme duree de reponse."""

    return hacheur.hash(secrets.token_hex(16))


def vers_user(ligne):

    return User(
        user_id=ligne["user_id"],
        username=ligne["username"],
        display_name=ligne["display_name"],
        role=ligne["role"]
    )


def vers_document(ligne):

    meta = json.loads(ligne["metadata_json"] or "{}")

    return {
        "document_id": ligne["document_id"],
        "nom": ligne["filename"],
        "format": ligne["format"],
        "taille_octets": meta.get("taille_octets"),
        "sections": meta.get("sections"),
        "mots": meta.get("mots"),
        "importe_par": meta.get("importe_par"),
        "importe_le": ligne["created_at"]
    }


def migrer(connexion):
    """Met la table jobs d'une base existante au schema courant.

    SQLite ne modifie pas une contrainte CHECK en place : la table est
    reconstruite (colonnes communes copiees) si une colonne manque ou
    si un type de tache recent n'est pas admis.
    """

    actuel = connexion.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' "
        "AND name = 'jobs'"
    ).fetchone()[0]
    colonnes = [
        ligne[1] for ligne in connexion.execute("PRAGMA table_info(jobs)")
    ]

    if "'reformulation'" in actuel and "runner_id" in colonnes:
        return

    schema = SCHEMA_API.read_text(encoding="utf-8")
    debut = schema.index("CREATE TABLE IF NOT EXISTS jobs (")
    creation = schema[debut:schema.index(");", debut) + 2].replace(
        "CREATE TABLE IF NOT EXISTS jobs (", "CREATE TABLE jobs_migration ("
    )
    communes = ", ".join(c for c in colonnes if c in creation)

    connexion.commit()
    connexion.execute("PRAGMA foreign_keys = OFF")
    try:
        connexion.execute("BEGIN IMMEDIATE")
        connexion.execute(creation)
        connexion.execute(
            f"INSERT INTO jobs_migration ({communes}) "
            f"SELECT {communes} FROM jobs"
        )
        connexion.execute("DROP TABLE jobs")
        connexion.execute("ALTER TABLE jobs_migration RENAME TO jobs")
        connexion.commit()
    finally:
        connexion.execute("PRAGMA foreign_keys = ON")

    # Index supprimes avec l'ancienne table.
    connexion.executescript(schema)


class Store:

    def __init__(self, db_path):

        self.db_path = initialize_database(db_path)

        with connect(self.db_path) as connexion:
            # Lectures et ecritures simultanees sans blocage.
            connexion.execute("PRAGMA journal_mode = WAL")
            connexion.executescript(
                SCHEMA_API.read_text(encoding="utf-8")
            )
            migrer(connexion)
            connexion.execute(
                "INSERT OR IGNORE INTO cles VALUES ('tentatives', ?)",
                (secrets.token_hex(32),)
            )
            self.cle_tentatives = bytes.fromhex(connexion.execute(
                "SELECT valeur FROM cles WHERE nom = 'tentatives'"
            ).fetchone()[0])

    # --- Comptes ---

    def create_user(self, username, display_name, role, password):

        username = normaliser(username)

        if not IDENTIFIANT_VALIDE.fullmatch(username):
            raise ValueError(
                "Identifiant invalide : 2 à 40 caractères parmi "
                "a-z, 0-9, point, tiret et tiret bas."
            )

        if role not in ROLES:
            raise ValueError(f"Rôle inconnu : {role}.")

        user = User(
            user_id=f"USR-{uuid.uuid4().hex[:12]}",
            username=username,
            display_name=display_name.strip() or username,
            role=role
        )

        with connect(self.db_path) as connexion:

            try:
                connexion.execute(
                    "INSERT INTO users (user_id, username, "
                    "display_name, role, password_hash, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        user.user_id, user.username, user.display_name,
                        user.role, hacheur.hash(password), time.time()
                    )
                )
            except sqlite3.IntegrityError:
                raise CompteExistant(
                    f"Le compte « {username} » existe déjà."
                ) from None

        self.audit(user.user_id, "compte_cree", user.username, {
            "role": user.role
        })

        return user

    def count_users(self):

        with connect(self.db_path) as connexion:
            return connexion.execute(
                "SELECT COUNT(*) FROM users"
            ).fetchone()[0]

    def username_exists(self, username):

        with connect(self.db_path) as connexion:
            return connexion.execute(
                "SELECT 1 FROM users WHERE username = ?",
                (normaliser(username),)
            ).fetchone() is not None

    def set_active(self, user_id, active):

        with connect(self.db_path) as connexion:
            connexion.execute(
                "UPDATE users SET active = ? WHERE user_id = ?",
                (int(active), user_id)
            )

    def authenticate(self, username, password):
        """User si le mot de passe est bon et le compte actif, sinon None."""

        with connect(self.db_path) as connexion:
            ligne = connexion.execute(
                "SELECT * FROM users WHERE username = ? AND active = 1",
                (normaliser(username),)
            ).fetchone()

        empreinte = (
            ligne["password_hash"] if ligne else empreinte_factice()
        )

        try:
            hacheur.verify(empreinte, password)
        except (VerifyMismatchError, InvalidHashError):
            return None

        return vers_user(ligne) if ligne else None

    # --- Sessions ---

    def create_session(self, user_id, maintenant, duree):

        jeton = secrets.token_urlsafe(32)

        with connect(self.db_path) as connexion:

            connexion.execute(
                "DELETE FROM sessions WHERE expires_at <= ?",
                (maintenant,)
            )
            connexion.execute(
                "INSERT INTO sessions VALUES (?, ?, ?, ?)",
                (
                    empreinte_jeton(jeton), user_id,
                    maintenant, maintenant + duree
                )
            )

        return jeton

    def session_user(self, jeton, maintenant):

        with connect(self.db_path) as connexion:
            ligne = connexion.execute(
                "SELECT users.* FROM sessions "
                "JOIN users ON users.user_id = sessions.user_id "
                "WHERE token_hash = ? AND expires_at > ? "
                "AND users.active = 1",
                (empreinte_jeton(jeton), maintenant)
            ).fetchone()

        return vers_user(ligne) if ligne else None

    def delete_session(self, jeton):

        with connect(self.db_path) as connexion:
            connexion.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (empreinte_jeton(jeton),)
            )

    # --- Tentatives de connexion ---

    def cle(self, username):
        """Empreinte HMAC de l'identifiant tente, jamais l'identifiant."""

        return hmac.new(
            self.cle_tentatives, normaliser(username).encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def record_failure(self, username, maintenant):

        with connect(self.db_path) as connexion:
            connexion.execute(
                "DELETE FROM login_failures WHERE at < ?",
                (maintenant - 24 * 3600,)
            )
            connexion.execute(
                "INSERT INTO login_failures VALUES (?, ?)",
                (self.cle(username), maintenant)
            )

    def recent_failures(self, username, depuis):
        """Nombre d'echecs depuis l'instant donne, et le plus ancien."""

        with connect(self.db_path) as connexion:
            nombre, premier = connexion.execute(
                "SELECT COUNT(*), MIN(at) FROM login_failures "
                "WHERE username = ? AND at > ?",
                (self.cle(username), depuis)
            ).fetchone()

        return nombre, premier

    def clear_failures(self, username):

        with connect(self.db_path) as connexion:
            connexion.execute(
                "DELETE FROM login_failures WHERE username = ?",
                (self.cle(username),)
            )

    # --- Supports importes ---

    def save_extraction(self, document_id, sections):

        with connect(self.db_path) as connexion:
            connexion.execute(
                "INSERT OR REPLACE INTO document_extractions "
                "VALUES (?, ?)",
                (document_id, json.dumps(sections, ensure_ascii=False))
            )

    def list_documents(self):

        with connect(self.db_path) as connexion:
            lignes = connexion.execute(
                "SELECT * FROM documents "
                "ORDER BY created_at DESC, document_id"
            ).fetchall()

        return [vers_document(ligne) for ligne in lignes]

    def enregistrer_document(
        self, document_id, nom, format, metadonnees, sections, user_id
    ):
        """Document, texte et journal en une seule transaction.

        Retourne faux si le document existait deja avec son texte.
        """

        with connect(self.db_path) as connexion:

            connexion.execute("BEGIN IMMEDIATE")

            if connexion.execute(
                "SELECT 1 FROM document_extractions WHERE document_id = ?",
                (document_id,)
            ).fetchone():
                return False

            connexion.execute(
                "INSERT OR IGNORE INTO documents "
                "(document_id, filename, format, metadata_json) "
                "VALUES (?, ?, ?, ?)",
                (
                    document_id, nom, format,
                    json.dumps(metadonnees, ensure_ascii=False)
                )
            )
            connexion.execute(
                "INSERT INTO document_extractions VALUES (?, ?)",
                (document_id, json.dumps(sections, ensure_ascii=False))
            )
            connexion.execute(
                "INSERT INTO audit_log "
                "(at, user_id, action, target, details_json) "
                "VALUES (?, ?, 'document_importe', ?, ?)",
                (
                    time.time(), user_id, document_id,
                    json.dumps({"nom": nom}, ensure_ascii=False)
                )
            )

        return True

    def get_document(self, document_id, avec_contenu=False,
                     exige_texte=False):

        with connect(self.db_path) as connexion:
            ligne = connexion.execute(
                "SELECT * FROM documents WHERE document_id = ?",
                (document_id,)
            ).fetchone()
            extraction = connexion.execute(
                "SELECT sections_json FROM document_extractions "
                "WHERE document_id = ?",
                (document_id,)
            ).fetchone()

        if ligne is None or (exige_texte and extraction is None):
            return None

        document = vers_document(ligne)

        if avec_contenu:
            document["contenu"] = [
                {
                    "type": section["type"],
                    "numero": section["number"],
                    "texte": section["text"]
                }
                for section in json.loads(
                    extraction[0] if extraction else "[]"
                )
            ]

        return document

    # --- Journal ---

    def audit(self, user_id, action, target=None, details=None):

        with connect(self.db_path) as connexion:
            connexion.execute(
                "INSERT INTO audit_log "
                "(at, user_id, action, target, details_json) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    time.time(), user_id, action, target,
                    json.dumps(details or {}, ensure_ascii=False)
                )
            )

    def audit_entries(self):

        with connect(self.db_path) as connexion:
            return connexion.execute(
                "SELECT * FROM audit_log ORDER BY entry_id"
            ).fetchall()
