"""Analyse psychométrique (étape 15), réservée aux enseignants."""

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from backend.security import require_role
from backend.services import analytics as service
from backend.store import User

router = APIRouter(prefix="/api/analytics", tags=["analytics"])
correcteur = require_role("enseignant", "admin")


class SessionResume(BaseModel):
    session_id: str
    titre: str
    cree_le: float
    synthetique: bool
    participants: int
    items: int


class IndicateursItem(BaseModel):
    item: str
    notion: str | None
    reponses: int
    p: float | None
    d: float | None
    point_biserial: float | None
    niveau_observe: str | None
    diagnostic: str | None
    score_estime: float | None


class Effectif(BaseModel):
    score: int
    effectif: int


class Comparaison(BaseModel):
    effectif: int
    spearman: float | None


class Rejet(BaseModel):
    ligne: int
    raison: str


class SessionDetail(BaseModel):
    session_id: str
    titre: str
    cree_le: float
    synthetique: bool
    participants: int
    items: list[IndicateursItem]
    distribution: list[Effectif]
    comparaison: Comparaison
    rejets: list[Rejet]
    nombre_rejets: int
    avertissements: list[str]


def base(request: Request):
    return request.app.state.settings.db_path


def journaliser(request, user, session):
    request.app.state.store.audit(user.user_id, "passation_importee", session["session_id"],
                                  {"synthetique": session["synthetique"]})
    return session


@router.post("/sessions", status_code=201, response_model=SessionDetail)
async def importer(
    request: Request,
    titre: str = Query(min_length=1, max_length=120),
    synthetique: bool = Query(False, description="réponses simulées, pas celles d'étudiants"),
    user: User = Depends(correcteur),
):
    """Importe un CSV participant;item;reponse envoyé tel quel dans le corps."""
    data = await request.body()
    session = await run_in_threadpool(service.importer, base(request), user, titre, data, synthetique)
    return await run_in_threadpool(journaliser, request, user, session)


@router.post("/demonstration", status_code=201, response_model=SessionDetail)
def demonstration(
    request: Request,
    participants: int = Query(60, ge=10, le=300),
    graine: int = Query(42, ge=0, le=2**31),
    user: User = Depends(correcteur),
):
    """Session de réponses simulées (modèle de Rasch), marquée synthétique."""
    return journaliser(request, user, service.demonstration(base(request), user, participants, graine))


@router.get("/sessions", response_model=list[SessionResume])
def lister(request: Request, user: User = Depends(correcteur)):
    return service.lister(base(request))


@router.get("/sessions/{session_id}", response_model=SessionDetail)
def consulter(session_id: str, request: Request, user: User = Depends(correcteur)):
    return service.analyser(base(request), session_id)
