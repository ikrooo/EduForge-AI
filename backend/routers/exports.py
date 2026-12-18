"""Exports pédagogiques (lot 14.6) : fichier à télécharger et journal."""

import json
import time
from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from backend.errors import ErreurAPI
from backend.security import current_user
from backend.store import User
from database.connection import connect
from exports.formats import to_docx, to_gift, to_latex, to_moodle_xml
from exports.model import from_content, from_variant, select_exportable

router = APIRouter(prefix="/api", tags=["exports"])

CORRECTEURS = ("enseignant", "admin")

FORMATS = {
    "moodle_xml": ("application/xml", "xml"),
    "gift": ("text/plain; charset=utf-8", "gift.txt"),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"),
    "latex": ("application/x-tex; charset=utf-8", "tex"),
}


class DemandeExport(BaseModel):

    model_config = ConfigDict(extra="forbid")

    format: Literal["moodle_xml", "gift", "docx", "latex"]
    version: Literal["etudiant", "enseignant"] = "etudiant"
    contenus: list[str] = Field(min_length=1, max_length=500)
    categorie: str = Field("EduForge", min_length=1, max_length=100)
    brouillon: bool = False


class EntreeJournal(BaseModel):

    cree_le: float
    utilisateur: str | None
    format: str
    version: str
    brouillon: bool
    contenus: list[str]


def charger(db_path, identifiants):
    """ExportItem dans l'ordre demandé ; 404 au premier identifiant inconnu."""
    items = []
    with connect(db_path) as connexion:
        for identifiant in identifiants:
            ligne = connexion.execute(
                "SELECT * FROM contents WHERE content_id = ?", (identifiant,)
            ).fetchone()
            if ligne is not None:
                items.append(from_content(dict(ligne)))
                continue
            ligne = connexion.execute(
                "SELECT * FROM variants WHERE variant_id = ?", (identifiant,)
            ).fetchone()
            if ligne is None:
                raise ErreurAPI(404, "contenu_introuvable",
                                f"Contenu ou variante introuvable : {identifiant[:100]}.")
            items.append(from_variant(dict(ligne)))
    return items


@router.post("/exports")
def exporter(demande: DemandeExport, request: Request, user: User = Depends(current_user)):
    """Fichier d'export. Moodle XML, GIFT et la version enseignant portent les corrigés."""

    if (demande.format in ("moodle_xml", "gift") or demande.version == "enseignant") \
            and user.role not in CORRECTEURS:
        raise ErreurAPI(403, "corriges_reserves",
                        "Les exports avec corrigés (Moodle XML, GIFT, version enseignant) "
                        "sont réservés aux enseignants.")

    identifiants = list(dict.fromkeys(demande.contenus))
    items = charger(request.app.state.settings.db_path, identifiants)

    retenus = select_exportable(items, demande.brouillon)
    if len(retenus) != len(items):
        refuses = [i.identifiant for i in items if i not in retenus]
        raise ErreurAPI(409, "contenus_non_approuves",
                        "Contenus non approuvés par un enseignant : "
                        + ", ".join(refuses[:20])
                        + ". Retirez-les ou cochez « brouillon ».")

    if demande.format == "moodle_xml":
        donnees = to_moodle_xml(retenus, demande.categorie, brouillon=demande.brouillon)
    elif demande.format == "gift":
        donnees = to_gift(retenus, demande.categorie, brouillon=demande.brouillon).encode("utf-8")
    elif demande.format == "docx":
        donnees = to_docx(retenus, demande.version, brouillon=demande.brouillon)
    else:
        donnees = to_latex(retenus, demande.version, brouillon=demande.brouillon).encode("utf-8")

    request.app.state.store.audit(user.user_id, "export", demande.format, {
        "version": demande.version, "brouillon": demande.brouillon,
        "contenus": identifiants,
    })

    type_, extension = FORMATS[demande.format]
    nom = f"eduforge_{time.strftime('%Y%m%d_%H%M%S')}_{demande.version}.{extension}"
    return Response(donnees, media_type=type_,
                    headers={"Content-Disposition": f'attachment; filename="{nom}"'})


@router.get("/exports", response_model=list[EntreeJournal])
def journal(request: Request, user: User = Depends(current_user)):
    """Cent derniers exports : tous pour un enseignant, les siens pour un auteur."""

    requete = (
        "SELECT a.at, a.target, a.details_json, u.username FROM audit_log a "
        "LEFT JOIN users u ON u.user_id = a.user_id WHERE a.action = 'export'"
    )
    parametres = ()
    if user.role not in CORRECTEURS:
        requete += " AND a.user_id = ?"
        parametres = (user.user_id,)
    with connect(request.app.state.settings.db_path) as connexion:
        lignes = connexion.execute(
            requete + " ORDER BY a.entry_id DESC LIMIT 100", parametres
        ).fetchall()

    entrees = []
    for ligne in lignes:
        details = json.loads(ligne["details_json"] or "{}")
        entrees.append(EntreeJournal(
            cree_le=ligne["at"], utilisateur=ligne["username"], format=ligne["target"],
            version=details.get("version", ""), brouillon=bool(details.get("brouillon")),
            contenus=details.get("contenus", []),
        ))
    return entrees
