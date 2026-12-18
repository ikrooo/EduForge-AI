"""Analyse des supports, generation et suivi des taches (lot 13.5)."""

from fastapi import APIRouter, Depends, Query, Request

from backend.errors import ErreurAPI
from backend.schemas import (
    DemandeGeneration,
    ObjectifsDocument,
    TacheDetail,
    TacheResume
)
from backend.security import current_user
from backend.services import generation
from backend.services.jobs import introuvable
from backend.store import User
from database.repository import QuestionBank


router = APIRouter(prefix="/api", tags=["taches"])

# Roles qui suivent les taches de tous les auteurs.
SUPERVISION = {"enseignant", "admin"}


def file(request: Request):

    return request.app.state.taches


def document_analysable(request, document_id):

    if not request.app.state.store.get_document(
        document_id, exige_texte=True
    ):
        raise ErreurAPI(404, "document_introuvable", "Document introuvable.")


def tache_visible(request, job_id, user, roles=SUPERVISION):
    """La tache de l'utilisateur, ou toute tache pour les roles donnes."""

    ligne = file(request).ligne(job_id)

    if ligne is None or (
        ligne["user_id"] != user.user_id and user.role not in roles
    ):
        raise introuvable()


@router.post(
    "/documents/{document_id}/analyse", status_code=202,
    response_model=TacheDetail
)
def analyser(
    document_id: str, request: Request, relancer: bool = False,
    user: User = Depends(current_user)
):

    document_analysable(request, document_id)

    job_id = file(request).submit(
        "analyse", {"document_id": document_id, "relancer": relancer}, user
    )

    return file(request).detail(job_id)


@router.get(
    "/documents/{document_id}/objectifs", response_model=ObjectifsDocument
)
def lister_objectifs(
    document_id: str, request: Request, user: User = Depends(current_user)
):

    document_analysable(request, document_id)

    liste = generation.objectifs(
        request.app.state.settings.db_path, document_id
    )

    if liste is None:
        raise ErreurAPI(
            404, "analyse_absente",
            "Ce support n'a pas encore été analysé."
        )

    return {"document_id": document_id, "objectifs": liste}


@router.post("/generation", status_code=202, response_model=TacheDetail)
def generer(
    demande: DemandeGeneration, request: Request,
    user: User = Depends(current_user)
):

    document_analysable(request, demande.document_id)

    liste = generation.objectifs(
        request.app.state.settings.db_path, demande.document_id
    )

    if liste is not None and demande.objectif >= len(liste):
        raise ErreurAPI(
            422, "objectif_inconnu",
            f"Objectif inconnu : ce support en compte {len(liste)}."
        )

    job_id = file(request).submit(
        "generation", demande.model_dump(), user
    )

    return file(request).detail(job_id)


@router.get("/contents/{content_id}/critiques")
def avis_du_critique(
    content_id: str, request: Request, user: User = Depends(current_user)
):
    """Avis du critique enregistres a la generation."""

    db_path = request.app.state.settings.db_path

    if QuestionBank(db_path).get_content(content_id) is None:
        raise ErreurAPI(404, "contenu_introuvable", "Contenu introuvable.")

    return generation.critiques(db_path, content_id)


@router.get("/jobs", response_model=list[TacheResume])
def lister_taches(request: Request, user: User = Depends(current_user)):

    return file(request).lister(user.user_id)


@router.get("/jobs/{job_id}", response_model=TacheDetail)
def consulter_tache(
    job_id: str, request: Request, apres: int = Query(0, ge=0),
    user: User = Depends(current_user)
):

    tache_visible(request, job_id, user)

    return file(request).detail(job_id, apres)


@router.post("/jobs/{job_id}/annuler", response_model=TacheDetail)
def annuler_tache(
    job_id: str, request: Request, user: User = Depends(current_user)
):

    tache_visible(request, job_id, user, roles={"admin"})
    file(request).annuler(job_id)

    return file(request).detail(job_id)
