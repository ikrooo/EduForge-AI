"""Banque de contenus : consultation, verification, validation."""

from fastapi import APIRouter, Body, Depends, Query, Request

from backend.errors import ErreurAPI
from backend.schemas import (
    ContenuDetail,
    ContenuResume,
    DemandeRevue,
    Difficulte,
    Rapport,
    ResultatRevue,
    StatutSQL,
    TypeContenu,
    TypeVariante,
    VarianteDetail,
    VarianteResume,
    VueEtudiant
)
from backend.security import current_user, require_role
from backend.services import bank as service
from backend.store import User
from database.management import BankManagement
from database.repository import QuestionBank


router = APIRouter(tags=["banque"])

validateur = require_role("enseignant", "admin")


def banque(request: Request):

    return QuestionBank(request.app.state.settings.db_path)


@router.get("/api/contents", response_model=list[ContenuResume])
def lister(
    request: Request,
    q: str | None = Query(None, max_length=200),
    type: TypeContenu | None = None,
    difficulte: Difficulte | None = None,
    bloom: str | None = Query(None, max_length=40),
    statut: StatutSQL | None = None,
    user: User = Depends(current_user)
):

    bank = banque(request)

    try:
        lignes = BankManagement(bank).search_contents(
            query=q, content_type=type, difficulty=difficulte,
            bloom_level=bloom, status=statut
        )
    except ValueError:
        raise ErreurAPI(
            422, "filtre_invalide", "Filtre de recherche invalide."
        ) from None

    return [
        service.resume(bank.get_content(ligne["content_id"]), bank)
        for ligne in lignes
    ]


@router.get("/api/contents/{content_id}", response_model=ContenuDetail)
def consulter(
    content_id: str, request: Request, user: User = Depends(current_user)
):

    return service.detail(content_id, banque(request))


@router.put("/api/contents/{content_id}", response_model=ContenuDetail)
def modifier(
    content_id: str, request: Request,
    donnees: dict = Body(description="contenu complet, sans statut"),
    user: User = Depends(current_user)
):
    """Remplace le contenu ; il repasse en attente, ses rapports sont effaces."""

    bank = banque(request)
    service.modifier(content_id, donnees, bank)
    request.app.state.store.audit(user.user_id, "contenu_modifie", content_id)

    return service.detail(content_id, bank)


@router.get(
    "/api/contents/{content_id}/etudiant", response_model=VueEtudiant
)
def vue_etudiant(
    content_id: str, request: Request, user: User = Depends(current_user)
):

    ligne = service.charger(banque(request), content_id)

    return service.student_view(
        content_id, ligne["content_type"], ligne["payload"]
    )


@router.post(
    "/api/contents/{content_id}/verification", response_model=Rapport
)
def verifier(
    content_id: str, request: Request, user: User = Depends(current_user)
):
    """Verification scientifique (sandbox ou SymPy) et difficulte."""

    rapport = service.verifier_une_fois(content_id, banque(request))
    request.app.state.store.audit(
        user.user_id, "verification", content_id,
        {"statut": rapport["statut"]}
    )

    return rapport


@router.post(
    "/api/contents/{content_id}/review", response_model=ResultatRevue
)
def valider_contenu(
    content_id: str, demande: DemandeRevue, request: Request,
    user: User = Depends(validateur)
):

    return service.review_content(
        content_id, "content", demande.statut, demande.commentaire,
        user, demande.forcer,
        bank=banque(request), store=request.app.state.store
    )


@router.get("/api/variants", response_model=list[VarianteResume])
def lister_variantes(
    request: Request,
    original_id: str | None = Query(None, max_length=100),
    type: TypeVariante | None = None,
    statut: StatutSQL | None = None,
    user: User = Depends(current_user)
):

    return [
        service.variante_resume(ligne)
        for ligne in BankManagement(banque(request)).list_variants(
            original_id=original_id, variant_type=type, status=statut
        )
    ]


@router.get("/api/variants/{variant_id}", response_model=VarianteDetail)
def consulter_variante(
    variant_id: str, request: Request, user: User = Depends(current_user)
):

    bank = banque(request)
    ligne = service.charger_variante(bank, variant_id)

    contenu = {
        cle: valeur for cle, valeur in ligne["payload"].items()
        if cle != "status"
    }
    # Le statut imbrique de la permutation ne fait pas foi non plus.
    if isinstance(contenu.get("content"), dict):
        contenu["content"] = {
            cle: valeur for cle, valeur in contenu["content"].items()
            if cle != "status"
        }

    return {
        **service.variante_resume(ligne),
        "contenu": contenu,
        "historique": service.historique(bank, variant_id, "variant")
    }


@router.get(
    "/api/variants/{variant_id}/etudiant", response_model=VueEtudiant
)
def vue_etudiant_variante(
    variant_id: str, request: Request, user: User = Depends(current_user)
):

    ligne = service.charger_variante(banque(request), variant_id)

    return service.student_view(
        variant_id, ligne["variant_type"], ligne["payload"]
    )


@router.post(
    "/api/variants/{variant_id}/review", response_model=ResultatRevue
)
def valider_variante(
    variant_id: str, demande: DemandeRevue, request: Request,
    user: User = Depends(validateur)
):

    bank = banque(request)
    service.charger_variante(bank, variant_id)

    return service.review_content(
        variant_id, "variant", demande.statut, demande.commentaire,
        user, demande.forcer, bank=bank, store=request.app.state.store
    )


@router.get("/api/dashboard")
def tableau_de_bord(request: Request, user: User = Depends(current_user)):
    """Nombre de contenus et de variantes par statut."""

    return BankManagement(banque(request)).dashboard()
