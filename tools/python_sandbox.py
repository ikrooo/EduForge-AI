import os
import shutil
import signal
import subprocess
import tempfile
import time

from tools.static_analyzer import analyze_code

from tools.verification_schemas import (
    SandboxLimits,
    ExecutionResult,
    SecurityIssue
)


def issue(message, category="execution"):

    return SecurityIssue(
        category=category,
        severity="critique",
        message=message
    )


def build_command(code, limits):

    return [
        "/usr/bin/bwrap",
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--cap-drop", "ALL",
        "--clearenv",
        "--ro-bind", "/usr", "/usr",
        "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64",
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",
        "--chdir", "/tmp",
        "--setenv", "PATH", "/usr/bin",

        "/usr/bin/prlimit",

        f"--cpu={limits.cpu_seconds}:{limits.cpu_seconds}",

        f"--as={limits.memory_mb * 1024 * 1024}",

        f"--fsize={limits.max_output_bytes}",

        "--nofile=32",
        "--core=0",
        "--",

        "/usr/bin/python3",
        "-I",
        "-S",
        "-B",
        "-u",
        "-c",
        code
    ]


def execute_python(
    code: str,
    limits: SandboxLimits | None = None
) -> ExecutionResult:

    limits = limits or SandboxLimits()

    start = time.perf_counter()

    # 1. Controle statique

    static = analyze_code(code, limits)

    if not static.security_passed:

        status = (
            "syntax_error"
            if any(
                i.category == "syntax"
                for i in static.issues
            )
            else "security_rejected"
        )

        return ExecutionResult(
            status=status,
            issues=static.issues
        )

    # 2. Verification du backend

    required = [
        "/usr/bin/bwrap",
        "/usr/bin/prlimit",
        "/usr/bin/python3"
    ]

    if not all(
        os.path.isfile(path)
        and os.access(path, os.X_OK)
        for path in required
    ):

        return ExecutionResult(
            status="isolation_unavailable",
            issues=[
                issue(
                    "Backend d'isolation indisponible.",
                    "security"
                )
            ]
        )

    command = build_command(code, limits)

    process = None

    try:

        # Les sorties sont redirigees vers des fichiers
        # temporaires et non accumulees en memoire.

        with tempfile.TemporaryFile() as stdout_file, \
             tempfile.TemporaryFile() as stderr_file:

            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=stdout_file,
                stderr=stderr_file,
                close_fds=True,
                start_new_session=True,
                env={
                    "PATH": "/usr/bin",
                    "LANG": "C.UTF-8"
                }
            )

            timed_out = False

            try:

                process.wait(
                    timeout=limits.timeout_seconds
                )

            except subprocess.TimeoutExpired:

                timed_out = True

                try:
                    os.killpg(
                        process.pid,
                        signal.SIGKILL
                    )
                except ProcessLookupError:
                    pass

                process.wait()

            stdout_file.seek(0)
            stderr_file.seek(0)

            stdout = stdout_file.read(
                limits.max_output_bytes
            ).decode(
                "utf-8",
                errors="replace"
            )

            stderr = stderr_file.read(
                limits.max_output_bytes
            ).decode(
                "utf-8",
                errors="replace"
            )

            duration = round(
                time.perf_counter() - start,
                4
            )

            if timed_out:

                return ExecutionResult(
                    status="timeout",
                    stdout=stdout,
                    stderr=stderr,
                    exit_code=process.returncode,
                    duration_seconds=duration,
                    execution_performed=True,
                    isolation_backend="bubblewrap",
                    issues=[
                        issue(
                            "Temps maximal depasse.",
                            "resource"
                        )
                    ]
                )

            # Echec de creation de l'environnement

            if stderr.startswith(
                ("bwrap:", "prlimit:")
            ):

                return ExecutionResult(
                    status="isolation_unavailable",
                    stderr=stderr,
                    exit_code=process.returncode,
                    duration_seconds=duration,
                    isolation_backend="bubblewrap",
                    issues=[
                        issue(
                            "Initialisation de la sandbox impossible.",
                            "security"
                        )
                    ]
                )

            # Limitation des ressources

            if (
                process.returncode in (
                    -signal.SIGXCPU,
                    -signal.SIGXFSZ,
                    -signal.SIGKILL,
                    128 + signal.SIGXCPU,
                    128 + signal.SIGXFSZ,
                    128 + signal.SIGKILL
                )
                or "MemoryError" in stderr
                or "File too large" in stderr
                or os.fstat(
                    stdout_file.fileno()
                ).st_size >= limits.max_output_bytes
                or os.fstat(
                    stderr_file.fileno()
                ).st_size >= limits.max_output_bytes
            ):

                return ExecutionResult(
                    status="resource_limit",
                    stdout=stdout,
                    stderr=stderr,
                    exit_code=process.returncode,
                    duration_seconds=duration,
                    execution_performed=True,
                    isolation_backend="bubblewrap",
                    isolation_active=True,
                    issues=[
                        issue(
                            "Limite de ressources atteinte.",
                            "resource"
                        )
                    ]
                )

            # Erreur Python

            if process.returncode != 0:

                return ExecutionResult(
                    status="runtime_error",
                    stdout=stdout,
                    stderr=stderr,
                    exit_code=process.returncode,
                    duration_seconds=duration,
                    execution_performed=True,
                    isolation_backend="bubblewrap",
                    isolation_active=True,
                    issues=[
                        issue(
                            "Erreur pendant l'execution Python."
                        )
                    ]
                )

            # Execution reussie

            return ExecutionResult(
                status="success",
                stdout=stdout,
                stderr=stderr,
                exit_code=0,
                duration_seconds=duration,
                execution_performed=True,
                isolation_backend="bubblewrap",
                isolation_active=True
            )

    except Exception as error:

        if process is not None and process.poll() is None:

            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

            process.wait()

        return ExecutionResult(
            status="internal_error",
            duration_seconds=round(
                time.perf_counter() - start,
                4
            ),
            issues=[
                issue(str(error))
            ]
        )
