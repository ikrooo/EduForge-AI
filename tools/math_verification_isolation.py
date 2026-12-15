import os
import json
import signal
import sys
import tempfile
import subprocess

from pathlib import Path

from agents.generation_schemas import (
    GeneratedQCM,
    GeneratedExercise
)

from tools.verification_schemas import (
    ScientificVerificationReport,
    SecurityIssue
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent

MAX_INPUT_BYTES = 65536
MAX_OUTPUT_BYTES = 16384


def verify_math_isolated(
    item,
    timeout_seconds: float = 5.0
) -> ScientificVerificationReport:

    if not isinstance(
        item,
        (GeneratedQCM, GeneratedExercise)
    ):

        raise TypeError("Contenu incompatible.")

    if not 0 < timeout_seconds <= 10:

        raise ValueError("Timeout invalide.")

    def failure(message, category="execution"):

        return ScientificVerificationReport(
            content_id=item.question_id,
            method="sympy",
            status="requires_human_review",
            explanation=message,
            issues=[
                SecurityIssue(
                    category=category,
                    severity="majeure",
                    message=message
                )
            ]
        )

    backend = Path("/usr/bin/prlimit")

    if not backend.is_file() or not os.access(
        backend, os.X_OK
    ):

        return failure(
            "Backend de limitation indisponible."
        )

    category = (
        "qcm"
        if isinstance(item, GeneratedQCM)
        else "exercise"
    )

    payload = json.dumps({
        "category": category,
        "content": item.model_dump(mode="json")
    }).encode("utf-8")

    if len(payload) > MAX_INPUT_BYTES:

        return failure(
            "Contenu trop volumineux.",
            category="resource"
        )

    memory = 512 * 1024 * 1024

    command = [
        str(backend),
        "--cpu=3:3",
        f"--as={memory}:{memory}",
        "--fsize=16384:16384",
        "--nofile=64:64",
        "--core=0:0",
        "--",
        sys.executable,
        "-B",
        "-m",
        "tools.math_verification_worker"
    ]

    environment = {
        "PATH": "/usr/bin:/bin",
        "PYTHONNOUSERSITE": "1",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "LC_ALL": "C.UTF-8"
    }

    process = None

    try:

        with tempfile.TemporaryFile() as stdout_file, \
             tempfile.TemporaryFile() as stderr_file:

            process = subprocess.Popen(
                command,
                cwd=PROJECT_ROOT,
                env=environment,
                stdin=subprocess.PIPE,
                stdout=stdout_file,
                stderr=stderr_file,
                start_new_session=True,
                close_fds=True
            )

            try:

                process.communicate(
                    input=payload,
                    timeout=timeout_seconds
                )

            except subprocess.TimeoutExpired:

                try:
                    os.killpg(
                        process.pid,
                        signal.SIGKILL
                    )
                except ProcessLookupError:
                    pass

                process.wait()

                return failure(
                    "Temps maximal de verification depasse.",
                    category="resource"
                )

            stdout_file.seek(0)
            stderr_file.seek(0)

            raw = stdout_file.read(
                MAX_OUTPUT_BYTES + 1
            )

            stderr = stderr_file.read(
                MAX_OUTPUT_BYTES
            ).decode("utf-8", errors="replace")

            if process.returncode != 0:

                resource_error = (
                    process.returncode < 0
                    or "MemoryError" in stderr
                    or "File too large" in stderr
                )

                return failure(
                    "Echec du processus de verification : "
                    + stderr[:300],
                    category=(
                        "resource"
                        if resource_error
                        else "execution"
                    )
                )

            if len(raw) > MAX_OUTPUT_BYTES:

                return failure(
                    "Rapport trop volumineux.",
                    category="resource"
                )

            report = (
                ScientificVerificationReport
                .model_validate_json(raw)
            )

            if (
                report.content_id != item.question_id
                or report.method != "sympy"
            ):

                return failure(
                    "Rapport scientifique incoherent."
                )

            return report.model_copy(
                update={
                    "explanation": (
                        report.explanation
                        + " Verification effectuee "
                        "dans un processus limite."
                    )
                }
            )

    except Exception as error:

        if process is not None and process.poll() is None:

            try:
                os.killpg(
                    process.pid,
                    signal.SIGKILL
                )
            except ProcessLookupError:
                pass

            process.wait()

        return failure(
            "Erreur de verification : "
            + str(error)[:300]
        )
