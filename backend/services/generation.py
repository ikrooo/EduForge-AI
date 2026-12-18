"""Analyse des supports et generation de contenus, en tache longue.

L'analyse d'un support (decoupage, objectifs) est faite une fois et
enregistree. Une generation reprend le graphe scientifique au noeud
`select`, publie un evenement par noeud, s'arrete entre deux noeuds
si l'annulation est demandee, puis enregistre en une transaction le
contenu, la critique, le rapport scientifique et la difficulte.
"""

import json
import time

from agents.generation_schemas import GeneratedSummary
from backend.routers.health import modeles_installes
from backend.services.jobs import EchecTache
from database.connection import connect
from database.repository import prepare_content
from tools.chunker import chunk_document
from tools.difficulty_estimator import estimate_content_difficulty
from workflows import nodes
from workflows.generation_graph import (
    build_generation_graph,
    create_generation_state,
    recursion_limit
)


def echec_agent(etape, erreur):
    """Echec d'un agent : Ollama arrete, ou autre cause."""

    if modeles_installes() is None:
        return EchecTache(
            "ollama_injoignable",
            "Ollama injoignable : lancez le service Ollama, puis "
            "relancez la tâche."
        )

    code = "analyse_echouee" if etape == "analyse" else "generation_echouee"

    return EchecTache(
        code, f"Échec à l'étape « {etape} » : {str(erreur)[:300]}"
    )


# --- Analyse ---

def document_pour_decoupage(db_path, document_id):
    """Document tel que load_document le rendrait, depuis la base."""

    with connect(db_path) as connexion:
        ligne = connexion.execute(
            "SELECT d.filename, e.sections_json FROM documents d "
            "JOIN document_extractions e USING (document_id) "
            "WHERE d.document_id = ?",
            (document_id,)
        ).fetchone()

    if ligne is None:
        raise EchecTache("document_introuvable", "Document introuvable.")

    nom = ligne["filename"]
    sections = [
        {**section, "source": nom}
        for section in json.loads(ligne["sections_json"])
    ]

    return {
        "filename": nom,
        "sections": sections,
        "full_text": "\n\n".join(
            f"[{section['type']} {section['number']}]\n{section['text']}"
            for section in sections
        )
    }


def lire_analyse(db_path, document_id):

    with connect(db_path) as connexion:
        ligne = connexion.execute(
            "SELECT payload_json, chunks_json FROM analyses "
            "WHERE document_id = ?",
            (document_id,)
        ).fetchone()

    if ligne is None:
        return None

    return {
        "analysis": json.loads(ligne["payload_json"]),
        "chunks": json.loads(ligne["chunks_json"])
    }


def enregistrer_analyse(db_path, document_id, analyse, objectifs, chunks):

    with connect(db_path) as connexion:

        connexion.execute("BEGIN IMMEDIATE")
        connexion.execute(
            "DELETE FROM objectives WHERE document_id = ?", (document_id,)
        )
        connexion.execute(
            "INSERT OR REPLACE INTO analyses VALUES (?, ?, ?, ?)",
            (
                document_id,
                json.dumps(analyse, ensure_ascii=False, default=str),
                json.dumps(chunks, ensure_ascii=False),
                time.time()
            )
        )
        connexion.executemany(
            "INSERT INTO objectives VALUES (?, ?, ?, ?, ?, ?)",
            [
                (
                    document_id, position, objectif.objective,
                    objectif.concept, objectif.bloom_level,
                    objectif.source_id
                )
                for position, objectif in enumerate(objectifs)
            ]
        )


def objectifs(db_path, document_id):
    """Objectifs de l'analyse enregistree, ou None sans analyse."""

    with connect(db_path) as connexion:

        if connexion.execute(
            "SELECT 1 FROM analyses WHERE document_id = ?", (document_id,)
        ).fetchone() is None:
            return None

        lignes = connexion.execute(
            "SELECT * FROM objectives WHERE document_id = ? "
            "ORDER BY position",
            (document_id,)
        ).fetchall()

    return [
        {
            "index": ligne["position"],
            "objectif": ligne["objective"],
            "concept": ligne["concept"],
            "bloom": ligne["bloom_level"],
            "source_id": ligne["source_id"]
        }
        for ligne in lignes
    ]


def obtenir_analyse(db_path, document_id, tache, relancer=False):
    """Analyse enregistree, ou nouvelle analyse ; (analyse, reutilisee)."""

    if not relancer:
        existante = lire_analyse(db_path, document_id)
        if existante is not None:
            tache.evenement("analyse", "Analyse existante réutilisée.")
            return existante, True

    document = document_pour_decoupage(db_path, document_id)
    chunks = chunk_document(document)
    tache.evenement("chunk", f"{len(chunks)} passages disponibles")
    tache.verifier()

    # Meme noeud que le graphe complet.
    etat = nodes.analyze_node({"chunks": chunks, "events": []})

    if etat["status"] == "failed":
        raise echec_agent("analyse", etat.get("error"))

    tache.verifier()

    enregistrer_analyse(
        db_path, document_id, etat["analysis"], etat["objectives"], chunks
    )
    tache.evenement(
        "analyse", f"{len(etat['objectives'])} objectifs identifiés"
    )

    return lire_analyse(db_path, document_id), False


def executer_analyse(tache, *, db_path):

    document_id = tache.params["document_id"]
    analyse, reutilisee = obtenir_analyse(
        db_path, document_id, tache, tache.params.get("relancer", False)
    )

    return {
        "document_id": document_id,
        "objectifs": len(analyse["analysis"]["objectives"]),
        "reutilisee": reutilisee
    }


# --- Generation ---

def rapport_frais(etat):
    """Rapport scientifique portant sur la version finale du contenu."""

    rapport = etat.get("scientific_report")
    historique = etat.get("scientific_history") or []
    item = etat.get("current_content")

    return bool(
        rapport is not None
        and historique
        and item is not None
        and historique[-1]["content_fingerprint"] == nodes.fingerprint(item)
    )


def executer_generation(tache, *, db_path):

    params = tache.params
    analyse, _ = obtenir_analyse(db_path, params["document_id"], tache)

    nombre = len(analyse["analysis"]["objectives"])
    if params["objectif"] >= nombre:
        raise EchecTache(
            "objectif_inconnu",
            f"Objectif inconnu : ce support en compte {nombre}."
        )

    etat = create_generation_state(
        document_path=params["document_id"],
        chunks=analyse["chunks"],
        analysis=analyse["analysis"],
        content_type=params["type"],
        difficulty=params["difficulte"],
        objective_index=params["objectif"],
        max_corrections=params["corrections_max"]
    )

    final = dict(etat)
    vus = len(etat["events"])

    for morceau in build_generation_graph().stream(
        etat, config={"recursion_limit": recursion_limit(etat)},
        stream_mode="updates"
    ):
        for noeud, mise_a_jour in morceau.items():

            mise_a_jour = mise_a_jour or {}
            final.update(mise_a_jour)

            evenements = mise_a_jour.get("events") or []
            message = (
                evenements[-1]["message"] if len(evenements) > vus
                else "Étape terminée."
            )
            vus = max(vus, len(evenements))

            tache.evenement(noeud, message)

        # Annulation controlee entre deux noeuds.
        tache.verifier()

    if final["status"] == "failed":
        # finalize reecrit current_step ; stop_reason garde l'etape.
        raison = final.get("stop_reason", "")
        etape = (
            raison.removesuffix("_failed") if raison.endswith("_failed")
            else "generation"
        )
        raise echec_agent(etape, final.get("error"))

    return enregistrer_generation(
        db_path, tache, final, params["document_id"]
    )


def enregistrer_generation(db_path, tache, final, document_id):
    """Contenu, critique, rapports et fin de tache : une transaction."""

    item = final["current_content"]
    donnees = prepare_content(item)
    revue = final.get("current_review")
    rapport = final["scientific_report"] if rapport_frais(final) else None
    difficulte = (
        None if isinstance(item, GeneratedSummary)
        else estimate_content_difficulty(item)
    )

    resultat = {
        "content_id": donnees["content_id"],
        "deja_existant": False,
        "statut_workflow": final["status"],
        "raison": final.get("stop_reason", ""),
        "verification": rapport.status if rapport is not None else None
    }

    with connect(db_path) as connexion:

        connexion.execute("BEGIN IMMEDIATE")

        existant = connexion.execute(
            "SELECT content_id FROM contents WHERE fingerprint = ?",
            (donnees["fingerprint"],)
        ).fetchone()

        if existant is not None:
            resultat.update(
                content_id=existant["content_id"], deja_existant=True,
                verification=None
            )
            tache.terminer(connexion, resultat)
            return resultat

        if connexion.execute(
            "SELECT 1 FROM contents WHERE content_id = ?",
            (donnees["content_id"],)
        ).fetchone():
            raise EchecTache(
                "identifiant_en_conflit",
                "Un autre contenu porte déjà cet identifiant : relancez "
                "la génération."
            )

        connexion.execute(
            "INSERT INTO contents (content_id, document_id, content_type, "
            "concept, bloom_level, difficulty, source_id, payload_json, "
            "fingerprint, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_review')",
            (
                donnees["content_id"], document_id, donnees["content_type"],
                donnees["concept"], donnees["bloom_level"],
                donnees["difficulty"], donnees["source_id"],
                donnees["payload_json"], donnees["fingerprint"]
            )
        )

        if revue is not None:
            connexion.execute(
                "INSERT INTO critic_reviews (content_id, job_id, decision, "
                "payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    donnees["content_id"], tache.job_id, revue.decision,
                    json.dumps(
                        revue.model_dump(mode="json"), ensure_ascii=False
                    ),
                    time.time()
                )
            )

        if rapport is not None:
            details = rapport.model_dump(mode="json")
            details["empreinte_contenu"] = donnees["fingerprint"]
            connexion.execute(
                "INSERT INTO verification_reports "
                "(content_id, method, status, payload_json) "
                "VALUES (?, ?, ?, ?)",
                (
                    donnees["content_id"], rapport.method, rapport.status,
                    json.dumps(details, ensure_ascii=False)
                )
            )

        if difficulte is not None:
            connexion.execute(
                "INSERT INTO difficulty_reports "
                "(content_id, score, estimated_difficulty, aligned, "
                "payload_json) VALUES (?, ?, ?, ?, ?)",
                (
                    donnees["content_id"], difficulte.score,
                    difficulte.estimated_difficulty,
                    int(difficulte.aligned),
                    json.dumps(difficulte.to_dict(), ensure_ascii=False)
                )
            )

        tache.terminer(connexion, resultat)

    return resultat


def critiques(db_path, content_id):

    with connect(db_path) as connexion:
        lignes = connexion.execute(
            "SELECT * FROM critic_reviews WHERE content_id = ? "
            "ORDER BY review_id",
            (content_id,)
        ).fetchall()

    return [
        {
            "review_id": ligne["review_id"],
            "job_id": ligne["job_id"],
            "decision": ligne["decision"],
            "critique": json.loads(ligne["payload_json"])
        }
        for ligne in lignes
    ]
