"""Une seule source de configuration pour les agents, DSPy et l'API."""

import os
import subprocess
import sys

from config import BASE_DIR


SANS_ENV_LOCAL = (
    "import dotenv; dotenv.load_dotenv = lambda *a, **k: False; "
)


def executer(code, **variables):
    """Processus separe : aucun effet sur le .env local ni sur la suite."""

    environnement = {
        nom: valeur for nom, valeur in os.environ.items()
        if not nom.startswith(("OLLAMA_", "EDUFORGE_"))
    }
    environnement.update(variables)

    sortie = subprocess.run(
        [sys.executable, "-c", SANS_ENV_LOCAL + code],
        capture_output=True,
        text=True,
        cwd=BASE_DIR,
        env=environnement
    )

    assert sortie.returncode == 0, sortie.stderr[-800:]

    return sortie.stdout.strip()


def test_dspy_lit_la_meme_url_que_les_agents():

    assert executer(
        "import config; config.OLLAMA_BASE_URL = 'http://exemple.test:1'; "
        "import optimization.lm_config as l; print(l.OLLAMA_BASE_URL)"
    ) == "http://exemple.test:1"


def test_dspy_utilise_le_modele_configure():

    assert executer(
        "import optimization.lm_config as l; print(l.create_lm().model)",
        OLLAMA_MODEL="modele-essai:1b"
    ) == "openai/modele-essai:1b"


def test_url_dspy_sans_barre_finale():

    assert executer(
        "import optimization.lm_config as l; "
        "print(l.create_lm().kwargs['api_base'])",
        OLLAMA_BASE_URL="http://exemple.test:1/"
    ) == "http://exemple.test:1/v1"


def test_solveur_utilise_le_modele_configure():

    assert executer(
        "import agents.solver as s; print(s.SOLVER_MODEL)",
        OLLAMA_SOLVER_MODEL="solveur-essai:1b"
    ) == "solveur-essai:1b"


def test_modeles_par_defaut_inchanges():

    assert executer(
        "import agents.solver as s, optimization.lm_config as l; "
        "print(l.MODEL_NAME, s.SOLVER_MODEL)"
    ) == "qwen2.5:3b llama3.2:3b"


def test_reglages_par_defaut():

    assert executer(
        "from backend.settings import load_settings; s = load_settings(); "
        "from database.connection import DATABASE_PATH; "
        "print(s.db_path == DATABASE_PATH, s.upload_dir.as_posix()[-12:], "
        "s.frontend_origin, s.session_hours, s.max_upload_mb)"
    ) == "True data/uploads http://localhost:5173 8 20"


def test_origine_du_frontend_configurable():

    assert executer(
        "from backend.settings import load_settings; "
        "print(load_settings().frontend_origin)",
        EDUFORGE_FRONTEND_ORIGIN="http://127.0.0.1:4000/"
    ) == "http://127.0.0.1:4000"


def test_application_lancee_par_compose():
    """compose.yaml demarre uvicorn sur backend.main:application."""

    assert "uvicorn backend.main:application --factory" in (
        BASE_DIR / "compose.yaml"
    ).read_text(encoding="utf-8")

    assert executer(
        "from backend.main import application; "
        "print('/api/health' in application().openapi()['paths'])"
    ) == "True"
