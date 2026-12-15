import json
import os
import signal
import subprocess
import sys
import tempfile
import time

from pathlib import Path
from dataclasses import dataclass

from tools.math_schemas import MathTask
from tools.math_engine import MathResult


PROJECT_ROOT = Path(__file__).resolve().parent.parent

MAX_OUTPUT_BYTES = 16384


@dataclass(frozen=True)
class IsolatedMathResult:

    status: str
    result: MathResult | None = None
    duration_seconds: float = 0.0
    resource_limits_applied: bool = False
    explanation: str = ""


def execute_math_isolated(
    task: MathTask,
    timeout_seconds: float = 5.0
) -> IsolatedMathResult:

    if not isinstance(task, MathTask):
        raise TypeError("MathTask attendue.")

    if not 0 < timeout_seconds <= 10:
        raise ValueError("Timeout invalide.")

    started = time.perf_counter()

    def elapsed():
        return round(time.perf_counter() - started, 4)

    backend = Path("/usr/bin/prlimit")

    if not backend.is_file() or not os.access(
        backend, os.X_OK
    ):

        return IsolatedMathResult(
            status="isolation_unavailable",
            explanation="Backend prlimit indisponible."
        )

    memory_bytes = 512 * 1024 * 1024

    command = [
        str(backend),
        "--cpu=3:3",
        f"--as={memory_bytes}:{memory_bytes}",
        "--fsize=16384:16384",
        "--nofile=64:64",
        "--core=0:0",
        "--",
        sys.executable,
        "-B",
        "-m",
        "tools.math_worker"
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
                    input=task.model_dump_json().encode("utf-8"),
                    timeout=timeout_seconds
                )

            except subprocess.TimeoutExpired:

                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

                process.wait()

                return IsolatedMathResult(
                    status="timeout",
                    duration_seconds=elapsed(),
                    explanation="Temps maximal depasse."
                )

            stdout_file.seek(0)
            stderr_file.seek(0)

            raw_output = stdout_file.read(
                MAX_OUTPUT_BYTES + 1
            )

            stderr = stderr_file.read(
                MAX_OUTPUT_BYTES
            ).decode("utf-8", errors="replace")

            if stderr.startswith("prlimit:"):

                return IsolatedMathResult(
                    status="isolation_unavailable",
                    duration_seconds=elapsed(),
                    explanation="Application des limites impossible."
                )

            if process.returncode != 0:

                resource_error = (
                    process.returncode < 0
                    or "MemoryError" in stderr
                    or "File too large" in stderr
                )

                return IsolatedMathResult(
                    status=(
                        "resource_limit"
                        if resource_error
                        else "worker_error"
                    ),
                    duration_seconds=elapsed(),
                    explanation=stderr[:500]
                )

            if len(raw_output) > MAX_OUTPUT_BYTES:

                return IsolatedMathResult(
                    status="resource_limit",
                    duration_seconds=elapsed(),
                    explanation="Sortie trop volumineuse."
                )

            data = json.loads(
                raw_output.decode("utf-8")
            )

            result = MathResult(**data)

            return IsolatedMathResult(
                status="success",
                result=result,
                duration_seconds=elapsed(),
                resource_limits_applied=True,
                explanation=(
                    "Calcul effectue dans un processus "
                    "soumis aux limites de ressources."
                )
            )

    except Exception as error:

        if process is not None and process.poll() is None:

            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

            process.wait()

        return IsolatedMathResult(
            status="internal_error",
            duration_seconds=elapsed(),
            explanation=str(error)
        )
