"""Import et consultation des supports de cours."""

from fastapi import APIRouter, Depends, Query, Request, Response
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel

from backend.errors import ErreurAPI
from backend.security import current_user
from backend.services.extraction import preparer, recevoir_async, traiter
from backend.store import User


router = APIRouter(prefix="/api/documents", tags=["documents"])


class Document(BaseModel):

    document_id: str
    nom: str
    format: str
    taille_octets: int | None
    sections: int | None
    mots: int | None
    importe_par: str | None
    importe_le: str


class Import(Document):

    deja_importe: bool


class Section(BaseModel):

    type: str
    numero: int
    texte: str


class DocumentDetaille(Document):

    contenu: list[Section]


@router.post(
    "",
    response_model=Import,
    status_code=201,
    openapi_extra={"requestBody": {
        "required": True,
        "content": {"application/octet-stream": {
            "schema": {"type": "string", "format": "binary"}
        }}
    }}
)
async def importer(
    request: Request,
    response: Response,
    nom: str = Query(max_length=500, description="nom du fichier"),
    droits_confirmes: bool = Query(
        description="droit d'utiliser ce support confirmé"
    ),
    user: User = Depends(current_user)
):
    """Importe un PDF ou un PPTX envoyé tel quel dans le corps."""

    store = request.app.state.store
    settings = request.app.state.settings
    limite = settings.max_upload_mb * 1024 * 1024

    nom_garde, extension = preparer(nom, droits_confirmes)

    annonce = request.headers.get("content-length", "")
    if annonce.isdigit() and int(annonce) > limite:
        raise ErreurAPI(
            413, "fichier_trop_gros",
            f"Fichier trop gros : au plus {settings.max_upload_mb} Mo."
        )

    # Reception sans fil d'execution ; le reste, bloquant, a part.
    temporaire, empreinte, taille = await recevoir_async(
        request.stream(), settings.upload_dir, extension, limite
    )

    document_id, deja = await run_in_threadpool(
        traiter, temporaire, empreinte, taille, nom_garde, extension,
        user, settings=settings, store=store
    )

    if deja:
        response.status_code = 200

    return {**store.get_document(document_id), "deja_importe": deja}


@router.get("", response_model=list[Document])
def lister(request: Request, user: User = Depends(current_user)):

    return request.app.state.store.list_documents()


@router.get("/{document_id}", response_model=DocumentDetaille)
def consulter(
    document_id: str, request: Request,
    user: User = Depends(current_user)
):

    document = request.app.state.store.get_document(
        document_id, avec_contenu=True
    )

    if document is None:
        raise ErreurAPI(
            404, "document_introuvable", "Document introuvable."
        )

    return document
