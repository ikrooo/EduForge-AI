"""Import et consultation des supports de cours."""

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel

from backend.errors import ErreurAPI
from backend.security import current_user
from backend.services.extraction import ingest
from backend.store import User
from database.repository import QuestionBank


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


def flux_synchrone(request: Request):
    """Lit le corps de la requete morceau par morceau, sans le garder."""

    import anyio.from_thread

    flux = request.stream().__aiter__()

    while True:
        try:
            morceau = anyio.from_thread.run(flux.__anext__)
        except StopAsyncIteration:
            return
        if morceau:
            yield morceau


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
def importer(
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

    document_id, deja = ingest(
        flux_synchrone(request), nom, user, droits_confirmes,
        settings=request.app.state.settings,
        bank=QuestionBank(request.app.state.settings.db_path),
        store=store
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
