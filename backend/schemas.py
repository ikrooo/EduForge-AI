"""Modeles des reponses de l'API pour la banque de contenus."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


StatutSQL = Literal["pending_review", "approved", "rejected", "needs_revision"]
TypeContenu = Literal["qcm", "theorique", "pratique", "fiche_revision"]
TypeVariante = Literal["option_shuffle", "numeric", "semantic"]
Difficulte = Literal["Facile", "Intermédiaire", "Difficile"]


class Rapport(BaseModel):
    """Dernier rapport de verification scientifique."""

    report_id: int
    methode: str
    statut: str
    explication: str
    verifie_le: str
    a_jour: bool
    details: dict


class RapportDifficulte(BaseModel):

    score: float
    difficulte_estimee: str
    alignee: bool
    recommandation: str | None


class Anomalie(BaseModel):

    critere: str
    gravite: str
    description: str
    suggestion: str


class Revue(BaseModel):

    review_id: int
    previous_status: str
    new_status: str
    reviewer: str
    comment: str
    created_at: str


class ContenuResume(BaseModel):

    content_id: str
    type: str
    concept: str
    bloom: str
    difficulte: str | None
    statut: StatutSQL
    document_id: str | None
    cree_le: str
    verification: str | None


class ContenuDetail(ContenuResume):

    contenu: dict
    rapport: Rapport | None
    rapport_difficulte: RapportDifficulte | None
    anomalies_bloquantes: list[Anomalie]
    historique: list[Revue]


class VarianteResume(BaseModel):

    variant_id: str
    variant_type: TypeVariante
    original_id: str | None
    template_id: str | None
    statut: StatutSQL
    cree_le: str
    # Variante reformulee : equivalence avec l'original jamais demontree.
    equivalence_demontree: bool | None


class VarianteDetail(VarianteResume):

    contenu: dict
    historique: list[Revue]


class VueEtudiant(BaseModel):
    """Enonce seul : aucune reponse, explication ni source."""

    identifiant: str
    type: str
    concept: str | None
    content: dict


class DemandeRevue(BaseModel):

    statut: StatutSQL
    commentaire: str = Field(max_length=2000)
    forcer: bool = False

    @field_validator("commentaire")
    @classmethod
    def non_vide(cls, valeur):

        if not valeur.strip():
            raise ValueError("commentaire vide")

        return valeur.strip()


class ResultatRevue(BaseModel):

    review_id: int
    identifier: str
    target: str
    previous_status: str
    new_status: str
    reviewer: str
    comment: str


# --- Taches longues (lot 13.5) ---

class EvenementTache(BaseModel):

    seq: int
    etape: str
    message: str
    horodatage: float


class ErreurTache(BaseModel):

    code: str
    message: str


class TacheResume(BaseModel):

    job_id: str
    type: Literal["analyse", "generation", "reformulation"]
    statut: Literal[
        "queued", "running", "succeeded", "failed", "cancelled",
        "interrupted"
    ]
    parametres: dict
    cree_le: float
    commence_le: float | None
    termine_le: float | None
    resultat: dict | None
    erreur: ErreurTache | None
    annulation_demandee: bool


class TacheDetail(TacheResume):

    evenements: list[EvenementTache]


class DemandeGeneration(BaseModel):

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1, max_length=40)
    objectif: int = Field(0, ge=0, le=500)
    type: Literal["qcm", "theorique", "pratique", "fiche_revision"] = "qcm"
    difficulte: Literal["Facile", "Intermédiaire", "Difficile"] = (
        "Intermédiaire"
    )
    corrections_max: int = Field(2, ge=0, le=3)


class Objectif(BaseModel):

    index: int
    objectif: str
    concept: str
    bloom: str
    source_id: str


class ObjectifsDocument(BaseModel):

    document_id: str
    objectifs: list[Objectif]
