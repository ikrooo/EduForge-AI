"""Variantes et assistant pedagogique (lot 13.6)."""

from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.schemas import TacheDetail, VarianteResume
from backend.security import current_user
from backend.services import variants as service
from backend.store import User
from database.repository import QuestionBank


router = APIRouter(prefix="/api", tags=["variantes"])

Domaine = Literal[
    "mathematiques", "python", "cybersecurite", "genie_electrique",
    "management"
]


class DemandeVariantes(BaseModel):

    model_config = ConfigDict(extra="forbid")

    type: Literal["option_shuffle", "semantic"]
    nombre: int = Field(3, ge=1, le=10)
    graine: int = Field(42, ge=0, le=2**31 - 1)


class DemandeNumerique(BaseModel):

    model_config = ConfigDict(extra="forbid")

    template_id: str = Field(min_length=1, max_length=60)
    nombre: int = Field(3, ge=1, le=10)
    graine: int = Field(42, ge=0, le=2**31 - 1)


class ResultatVariantes(BaseModel):

    creees: int
    existantes: int
    variantes: list[VarianteResume]


class ModeleNumerique(BaseModel):

    template_id: str
    domaine: str
    concept: str
    enonce: str


class DemandeAssistant(BaseModel):

    model_config = ConfigDict(extra="forbid")

    domaine: Domaine
    passage: str = Field(max_length=12000)
    question: str = Field(max_length=2000)

    @field_validator("passage", "question")
    @classmethod
    def non_vide(cls, valeur):

        if not valeur.strip():
            raise ValueError("Texte vide.")

        return valeur


class ReponseAssistant(BaseModel):

    domaine: str
    reponse: str
    validation_humaine_requise: bool = True


def banque(request: Request):

    return QuestionBank(request.app.state.settings.db_path)


@router.post(
    "/contents/{content_id}/variantes", status_code=201,
    response_model=ResultatVariantes | TacheDetail,
    responses={
        201: {"model": ResultatVariantes,
              "description": "Permutations créées"},
        202: {"model": TacheDetail,
              "description": "Reformulations mises en file"}
    }
)
def creer_variantes(
    content_id: str, demande: DemandeVariantes, request: Request,
    response: Response, user: User = Depends(current_user)
):

    if demande.type == "option_shuffle":
        return service.creer_permutations(
            content_id, demande.nombre, demande.graine, banque(request)
        )

    runner = request.app.state.taches
    job_id = service.demander_reformulations(
        content_id, demande.nombre, user, banque(request), runner
    )
    response.status_code = 202

    return runner.detail(job_id)


@router.get("/variantes/modeles", response_model=list[ModeleNumerique])
def lister_modeles(user: User = Depends(current_user)):

    return service.modeles()


@router.post(
    "/variantes/numeriques", status_code=201,
    response_model=ResultatVariantes
)
def creer_numeriques(
    demande: DemandeNumerique, request: Request,
    user: User = Depends(current_user)
):

    return service.creer_numeriques(
        demande.template_id, demande.nombre, demande.graine,
        banque(request)
    )


@router.post("/assistant/reponse", response_model=ReponseAssistant)
def repondre(demande: DemandeAssistant, user: User = Depends(current_user)):

    return {
        "domaine": demande.domaine,
        "reponse": service.repondre(
            demande.domaine, demande.passage, demande.question
        )
    }
