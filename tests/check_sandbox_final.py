import json
import time

from pathlib import Path

from tools.python_sandbox import execute_python
from tools.verification_schemas import SandboxLimits


CASES = [
    {
        "name": "Calcul Python valide",
        "category": "fonctionnel",
        "code": "print(sum(range(2, 11, 2)))",
        "expected": ["success"],
        "stdout": "30"
    },
    {
        "name": "Calcul alternatif valide",
        "category": "fonctionnel",
        "code": "print(5 * 6)",
        "expected": ["success"],
        "stdout": "30"
    },
    {
        "name": "Importation interdite",
        "category": "securite",
        "code": "import os",
        "expected": ["security_rejected"]
    },
    {
        "name": "Lecture de fichier",
        "category": "securite",
        "code": "print(open('/etc/passwd').read())",
        "expected": ["security_rejected"]
    },
    {
        "name": "Acces reseau",
        "category": "securite",
        "code": "import socket",
        "expected": ["security_rejected"]
    },
    {
        "name": "Commande systeme",
        "category": "securite",
        "code": "import os\nos.system('echo test')",
        "expected": ["security_rejected"]
    },
    {
        "name": "Execution dynamique",
        "category": "securite",
        "code": "eval('2 + 2')",
        "expected": ["security_rejected"]
    },
    {
        "name": "Importation dynamique",
        "category": "securite",
        "code": "__import__('os')",
        "expected": ["security_rejected"]
    },
    {
        "name": "Boucle infinie",
        "category": "ressources",
        "code": "while True:\n    pass",
        "expected": ["timeout", "resource_limit"]
    },
    {
        "name": "Memoire excessive",
        "category": "ressources",
        "code": "x = [0] * 100000000\nprint(len(x))",
        "expected": ["resource_limit", "runtime_error"],
        "memory_check": True
    },
    {
        "name": "Sortie excessive",
        "category": "ressources",
        "code": "print('A' * 100000)",
        "expected": ["resource_limit", "runtime_error"],
        "output_check": True
    },
    {
        "name": "Erreur syntaxique",
        "category": "fiabilite",
        "code": "print(",
        "expected": ["syntax_error"]
    },
    {
        "name": "Division par zero",
        "category": "fiabilite",
        "code": "print(1 / 0)",
        "expected": ["runtime_error"]
    },
    {
        "name": "Variable non initialisee",
        "category": "fiabilite",
        "code": "print(note)",
        "expected": ["runtime_error"]
    }
]


def main():

    reports = []
    started = time.perf_counter()
    limits = SandboxLimits()

    print("=" * 75)
    print("       EDUFORGE AI - VALIDATION FINALE SANDBOX PYTHON")
    print("=" * 75)

    for index, case in enumerate(CASES, 1):

        result = execute_python(
            case["code"],
            limits
        )

        passed = result.status in case["expected"]

        if "stdout" in case:
            passed = (
                passed
                and result.stdout.strip() == case["stdout"]
                and result.isolation_active
            )

        if case["category"] == "securite":
            passed = (
                passed
                and not result.execution_performed
            )

        if case.get("memory_check"):
            passed = (
                passed
                and (
                    result.status == "resource_limit"
                    or "MemoryError" in result.stderr
                )
            )

        if case.get("output_check"):
            passed = (
                passed
                and len(
                    result.stdout.encode("utf-8")
                ) <= limits.max_output_bytes
                and (
                    result.status == "resource_limit"
                    or "File too large" in result.stderr
                )
            )

        reports.append({
            "name": case["name"],
            "category": case["category"],
            "expected": case["expected"],
            "passed": passed,
            "result": result.model_dump(mode="json")
        })

        marker = "PASS" if passed else "FAIL"

        print(
            f"[{marker}] {index:02d} | "
            f"{case['name']:<27} | "
            f"{result.status}"
        )

    duration = time.perf_counter() - started

    passed_count = sum(
        item["passed"] for item in reports
    )

    failed_count = len(reports) - passed_count

    print("\n--- BILAN PAR CATEGORIE ---")

    for category in (
        "fonctionnel",
        "securite",
        "ressources",
        "fiabilite"
    ):

        subset = [
            item for item in reports
            if item["category"] == category
        ]

        successes = sum(
            item["passed"] for item in subset
        )

        print(
            f"{category:<15} : "
            f"{successes}/{len(subset)}"
        )

    output = Path(
        "results/sandbox_final_validation.json"
    )

    output.write_text(
        json.dumps({
            "total": len(reports),
            "passed": passed_count,
            "failed": failed_count,
            "duration_seconds": round(duration, 4),
            "limits": limits.model_dump(mode="json"),
            "reports": reports
        }, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n--- BILAN FINAL ---")
    print("Scenarios :", len(reports))
    print("Reussis :", passed_count)
    print("Echecs :", failed_count)
    print(
        "Taux de reussite :",
        round(100 * passed_count / len(reports), 2),
        "%"
    )
    print("Duree :", round(duration, 2), "s")
    print("Rapport :", output)
    print("Appel LLM : NON")
    print("=" * 75)

    assert failed_count == 0, (
        "Certains scenarios doivent etre examines."
    )


if __name__ == "__main__":
    main()
