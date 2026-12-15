import json
import shutil
import subprocess
import tempfile

from pathlib import Path


def main():

    print("=" * 65)
    print("     EDUFORGE AI - DIAGNOSTIC BUBBLEWRAP")
    print("=" * 65)

    binary = shutil.which("bwrap")

    if binary is None:
        raise RuntimeError("Bubblewrap non installe.")

    print("[OK] Bubblewrap disponible :", binary)

    with tempfile.TemporaryDirectory() as directory:

        secret = Path(directory) / "isolation_test.txt"

        secret.write_text(
            "EDUFORGE_ISOLATION_TEST",
            encoding="utf-8"
        )

        host_network = Path(
            "/proc/self/ns/net"
        ).readlink()

        host_pid = Path(
            "/proc/self/ns/pid"
        ).readlink()

        # Script de diagnostic de confiance.
        # Il ne provient pas d'un LLM.

        probe = f"""
import os
import json
from pathlib import Path

report = {{
    "calculation": sum(range(2, 11, 2)),
    "host_file_visible": Path({str(secret)!r}).exists(),
    "project_disk_visible": Path("/mnt/c").exists(),
    "home_visible": Path("/home").exists(),
    "network_namespace": os.readlink("/proc/self/ns/net"),
    "pid_namespace": os.readlink("/proc/self/ns/pid"),
    "environment": sorted(os.environ.keys())
}}

try:
    Path("/usr/eduforge_test.txt").write_text("test")
    report["system_read_only"] = False
except OSError:
    report["system_read_only"] = True

print(json.dumps(report))
"""

        command = [
            binary,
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
            "/usr/bin/python3",
            "-I",
            "-S",
            "-c",
            probe
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            check=True
        )

        report = json.loads(result.stdout)

        print("\n--- RESULTATS ---")

        print(json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ))

        assert report["calculation"] == 30

        assert not report["host_file_visible"]

        assert not report["project_disk_visible"]

        assert not report["home_visible"]

        assert report["system_read_only"]

        assert report["network_namespace"] != str(
            host_network
        )

        assert report["pid_namespace"] != str(
            host_pid
        )

        print("\n--- BILAN ---")

        print("[OK] Execution Python fonctionnelle")
        print("[OK] Fichiers temporaires hote inaccessibles")
        print("[OK] Disque Windows non expose")
        print("[OK] Dossier personnel non expose")
        print("[OK] Systeme monte en lecture seule")
        print("[OK] Namespace reseau distinct")
        print("[OK] Namespace PID distinct")
        print("[OK] Isolation de base validee")

    print("=" * 65)


if __name__ == "__main__":
    main()
