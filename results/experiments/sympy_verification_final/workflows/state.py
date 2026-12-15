from typing import Literal, TypedDict

from agents.schemas import LearningObjective

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise,
    GeneratedSummary,
    Difficulty
)

from agents.critic_schemas import HybridReview

from tools.verification_schemas import (
    ScientificVerificationReport,
    SandboxLimits
)


ContentType = Literal[
    "qcm",
    "theorique",
    "pratique",
    "fiche_revision"
]

GeneratedContent = (
    GeneratedQCM
    | GeneratedExercise
    | GeneratedSummary
)

WorkflowStatus = Literal[
    "initialized",
    "document_loaded",
    "document_chunked",
    "analyzed",
    "generated",
    "evaluated",
    "scientifically_checked",
    "corrected",
    "accepted_pending_verification",
    "requires_human_review",
    "failed"
]


class GraphState(TypedDict, total=False):

    # Configuration utilisateur
    document_path: str
    content_type: ContentType
    difficulty: Difficulty
    objective_index: int
    max_corrections: int

    # Traitement documentaire
    document: dict
    sections: list[dict]
    chunks: list[dict]

    # Analyse pedagogique
    analysis: dict
    objectives: list[LearningObjective]
    selected_objective: LearningObjective
    selected_chunk: dict

    # Generation
    initial_content: GeneratedContent
    current_content: GeneratedContent

    # Evaluation critique
    current_review: HybridReview | None

    # Verification scientifique
    scientific_report: ScientificVerificationReport | None
    scientific_history: list[dict]
    scientific_checks: int
    scientific_limits: SandboxLimits

    # Reflection Loop
    corrections: int
    evaluations: int
    history: list[dict]
    seen_contents: list[str]

    # Suivi du workflow
    status: WorkflowStatus
    current_step: str
    events: list[dict]
    stop_reason: str

    # Gestion des erreurs
    error: str | None

    # Verification finale
    final_verification_required: bool


def create_initial_state(
    document_path: str,
    content_type: ContentType = "qcm",
    difficulty: Difficulty = "Intermédiaire",
    objective_index: int = 0,
    max_corrections: int = 2
) -> GraphState:

    if not document_path.strip():
        raise ValueError("Chemin du document vide.")

    if content_type not in (
        "qcm",
        "theorique",
        "pratique",
        "fiche_revision"
    ):
        raise ValueError("Type de contenu invalide.")

    if difficulty not in (
        "Facile",
        "Intermédiaire",
        "Difficile"
    ):
        raise ValueError("Difficulte invalide.")

    if type(objective_index) is not int or objective_index < 0:
        raise ValueError("Indice objectif invalide.")

    if type(max_corrections) is not int or max_corrections < 0:
        raise ValueError("Limite de corrections invalide.")

    return GraphState(
        document_path=document_path,
        content_type=content_type,
        difficulty=difficulty,
        objective_index=objective_index,
        max_corrections=max_corrections,

        sections=[],
        chunks=[],
        analysis={},
        objectives=[],

        scientific_report=None,
        scientific_history=[],
        scientific_checks=0,
        scientific_limits=SandboxLimits(),

        corrections=0,
        evaluations=0,
        history=[],
        seen_contents=[],
        events=[],

        status="initialized",
        current_step="initialization",
        stop_reason="",
        error=None,

        final_verification_required=True
    )
