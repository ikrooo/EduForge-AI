import json
import time

from pathlib import Path
from collections import Counter

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)

from tools.math_schemas import MathTask

from tools.math_qcm_verifier import verify_math_qcm
from tools.math_exercise_verifier import verify_math_exercise


# ==========================================
# REFERENCES DE TEST
# ==========================================

qcm_reference = json.loads(
    Path("results/generated_questions.json")
    .read_text(encoding="utf-8")
)[0]

exercise_reference = json.loads(
    Path("results/generated_exercises.json")
    .read_text(encoding="utf-8")
)[0]


def make_qcm(
    statement,
    options,
    correct="B"
):

    item = GeneratedQCM.model_validate(
        qcm_reference
    ).model_dump()

    item["content"].update({
        "question": statement,
        "option_a": options[0],
        "option_b": options[1],
        "option_c": options[2],
        "option_d": options[3],
        "correct_answer": correct,
        "explanation": "Reference mathematique controlee."
    })

    return GeneratedQCM.model_validate(item)


def make_exercise(statement, answer):

    item = GeneratedExercise.model_validate(
        exercise_reference
    ).model_dump()

    item["question_type"] = "theorique"

    item["content"].update({
        "statement": statement,
        "expected_answer": answer,
        "explanation": "Reference mathematique controlee.",
        "solution_code": ""
    })

    return GeneratedExercise.model_validate(item)


# ==========================================
# SCENARIOS EXPERIMENTAUX
# ==========================================

cases = [

    (
        "QCM arithmetique correct",
        make_qcm(
            "Calculer la valeur de 2+3*4.",
            ["10", "14", "20", "30"]
        ),
        MathTask(
            operation="calculate",
            expression="2+3*4"
        ),
        "verified"
    ),

    (
        "QCM avec mauvaise reponse",
        make_qcm(
            "Calculer la valeur de 2+3*4.",
            ["10", "14", "20", "30"],
            correct="A"
        ),
        MathTask(
            operation="calculate",
            expression="2+3*4"
        ),
        "incorrect"
    ),

    (
        "QCM avec fractions equivalentes",
        make_qcm(
            "Calculer la somme 1/3+1/6.",
            ["1/3", "1/2", "0.5", "2/3"]
        ),
        MathTask(
            operation="calculate",
            expression="1/3+1/6"
        ),
        "ambiguous"
    ),

    (
        "QCM algebrique",
        make_qcm(
            "Identifier une expression equivalente a (x+1)^2.",
            [
                "x^2",
                "x^2+2*x+1",
                "x+1",
                "2*x"
            ]
        ),
        MathTask(
            operation="simplify",
            expression="(x+1)^2"
        ),
        "verified"
    ),

    (
        "QCM equation quadratique",
        make_qcm(
            "Resoudre dans R l'equation x^2-9=0.",
            [
                "{3}",
                "{3, -3}",
                "{-3}",
                "{0}"
            ]
        ),
        MathTask(
            operation="solve",
            expression="x^2-9=0"
        ),
        "verified"
    ),

    (
        "Exercice equation incomplete",
        make_exercise(
            "Resoudre dans R l'equation x^2-9=0.",
            "{3}"
        ),
        MathTask(
            operation="solve",
            expression="x^2-9=0"
        ),
        "incorrect"
    ),

    (
        "Exercice derivation correcte",
        make_exercise(
            "Calculer la derivee de la fonction x^3.",
            "3*x^2"
        ),
        MathTask(
            operation="differentiate",
            expression="x^3"
        ),
        "verified"
    ),

    (
        "Exercice derivation incorrecte",
        make_exercise(
            "Calculer la derivee de la fonction x^3.",
            "2*x"
        ),
        MathTask(
            operation="differentiate",
            expression="x^3"
        ),
        "incorrect"
    ),

    (
        "Exercice primitive correcte",
        make_exercise(
            "Determiner la primitive generale de 2*x.",
            "x^2+C"
        ),
        MathTask(
            operation="integrate",
            expression="2*x"
        ),
        "verified"
    ),

    (
        "Exercice integrale definie",
        make_exercise(
            "Calculer l'integrale de 2*x entre 0 et 2.",
            "4"
        ),
        MathTask(
            operation="definite_integral",
            expression="2*x",
            lower="0",
            upper="2"
        ),
        "verified"
    ),

    (
        "Equation avec domaine restreint",
        make_exercise(
            "Resoudre dans R l'equation x/x=1.",
            "Reals"
        ),
        MathTask(
            operation="solve",
            expression="x/x=1"
        ),
        "not_verifiable"
    ),

    (
        "Reponse en langage naturel",
        make_exercise(
            "Calculer la valeur de l'expression 2+2.",
            "La reponse est quatre."
        ),
        MathTask(
            operation="calculate",
            expression="2+2"
        ),
        "requires_human_review"
    )
]


# ==========================================
# EXECUTION DE L'EXPERIENCE
# ==========================================

reports = []

started = time.perf_counter()

print("=" * 70)
print("    EDUFORGE AI - VERIFICATION MATHEMATIQUE FINALE")
print("=" * 70)

for index, (name, item, task, expected) in enumerate(cases, 1):

    if isinstance(item, GeneratedQCM):

        report = verify_math_qcm(item, task)
        category = "QCM"

    else:

        report = verify_math_exercise(item, task)
        category = "Exercice"

    passed = report.status == expected

    marker = "PASS" if passed else "FAIL"

    print(f"\n[{marker}] {index:02d} - {name}")

    print("Type :", category)
    print("Operation :", task.operation)
    print("Expression :", task.expression)
    print("Reponse attendue :", report.expected_answer)
    print("Resultat SymPy :", report.computed_answer)
    print("Statut :", report.status)

    if report.matching_options:
        print("Options correspondantes :", report.matching_options)

    reports.append({
        "case": name,
        "origin": "controlled_reference",
        "category": category,
        "task": task.model_dump(mode="json"),
        "content": item.model_dump(mode="json"),
        "expected_status": expected,
        "passed": passed,
        "report": report.model_dump(mode="json")
    })


duration = time.perf_counter() - started

counts = Counter(
    item["report"]["status"]
    for item in reports
)

passed_count = sum(
    item["passed"]
    for item in reports
)

output = Path(
    "results/math_verification_final.json"
)

output.write_text(
    json.dumps({
        "total": len(reports),
        "passed": passed_count,
        "failed": len(reports) - passed_count,
        "duration_seconds": round(duration, 4),
        "status_counts": dict(counts),
        "reports": reports
    }, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n--- BILAN FINAL ---")

print("Scenarios :", len(reports))
print("Reussis :", passed_count)
print("Echecs :", len(reports) - passed_count)

for status, count in counts.items():
    print(status, ":", count)

print(
    "Taux de conformite :",
    round(100 * passed_count / len(reports), 2),
    "%"
)

print("Duree :", round(duration, 2), "s")

print("Rapport :", output)
print("Origine des contenus : REFERENCES CONTROLEES")
print("Appel LLM : NON")
print("Validation pedagogique : OBLIGATOIRE")
print("=" * 70)

assert passed_count == len(reports)
