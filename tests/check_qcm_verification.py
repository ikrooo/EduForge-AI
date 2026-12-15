import json
from pathlib import Path

from agents.generation_schemas import GeneratedQCM
from tools.qcm_verifier import verify_qcm


def load(filename):

    return json.loads(
        Path("results", filename)
        .read_text(encoding="utf-8")
    )


original = GeneratedQCM.model_validate(
    load("generated_questions.json")[1]
)

reflection = GeneratedQCM.model_validate(
    load("reflection_qcm2.json")["final_content"]
)

langgraph = GeneratedQCM.model_validate(
    load("langgraph_real_workflow.json")
    ["workflow"]["current_content"]
)

# Version de reference corrigee manuellement

reference_data = original.model_dump()

reference_data["content"].update({
    "question": (
        "Quel message affiche ce programme Python ?\n"
        "```python\n"
        "note = 14\n"
        "if note >= 16:\n"
        "    print('Tres bien')\n"
        "elif note >= 10:\n"
        "    print('Admis')\n"
        "else:\n"
        "    print('Ajourné')\n"
        "```"
    ),
    "option_a": "Tres bien",
    "option_b": "Admis",
    "option_c": "Ajourné",
    "option_d": "Erreur",
    "correct_answer": "B",
    "explanation": (
        "14 est inferieur a 16 et superieur "
        "ou egal a 10. Le programme affiche Admis."
    )
})

reference = GeneratedQCM.model_validate(
    reference_data
)

wrong_data = reference.model_dump()
wrong_data["content"]["correct_answer"] = "C"

wrong = GeneratedQCM.model_validate(wrong_data)

cases = [
    ("QCM initial Qwen", original, "generated"),
    (
        "QCM Reflection Loop",
        reflection,
        "generated"
    ),
    (
        "QCM final LangGraph",
        langgraph,
        "generated"
    ),
    (
        "QCM de reference corrige manuellement",
        reference,
        "human_reference"
    ),
    (
        "Reponse C volontairement incorrecte",
        wrong,
        "controlled_test"
    )
]

reports = []

print("=" * 65)
print("     EDUFORGE AI - VERIFICATION DES QCM")
print("=" * 65)

for title, item, origin in cases:

    report = verify_qcm(item)

    print("\n---", title.upper(), "---")
    print("Origine :", origin)
    print("Reponse indiquee :", item.content.correct_answer)
    print("Resultat calcule :", report.computed_answer)
    print("Options correspondantes :", report.matching_options)
    print("Statut :", report.status)

    if report.execution:

        print(
            "Statut execution :",
            report.execution.status
        )

        if report.execution.stderr:
            print(report.execution.stderr.strip())

        print(
            "Duree :",
            report.execution.duration_seconds,
            "s"
        )

    print("Conclusion :", report.explanation)

    reports.append({
        "case": title,
        "origin": origin,
        "report": report.model_dump(mode="json")
    })

output = Path(
    "results/qcm_verification_reports.json"
)

output.write_text(
    json.dumps(
        reports,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

assert [
    r["report"]["status"]
    for r in reports
] == [
    "not_verifiable",
    "requires_human_review",
    "not_verifiable",
    "verified",
    "incorrect"
]

print("\n--- COMPARAISON DU CAS NOTE = 14 ---")

print("Reponse historique du solveur Llama : C")
print("Resultat Python de la version de reference : Admis")
print("Proposition correspondante : B")
print("Reference Python corrigee manuellement : OUI")

print("\n--- BILAN ---")
print("Cas testes : 5")
print("[OK] Code absent detecte")
print("[OK] Variable non initialisee detectee")
print("[OK] Reponse correcte confirmee sur la reference")
print("[OK] Reponse incorrecte detectee")
print("[OK] Rapports sauvegardes")
print("Jugement LLM utilise : NON")
print("Validation pedagogique finale : EN ATTENTE")
print("=" * 65)
