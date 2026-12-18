import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

# Application
APP_NAME = os.getenv("APP_NAME", "EduForge AI")

# Configuration du LLM
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL", "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

# Modele different du generateur, pour une reponse independante.
OLLAMA_SOLVER_MODEL = os.getenv(
    "OLLAMA_SOLVER_MODEL", "llama3.2:3b"
)

LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "180"))
LLM_CONTEXT_SIZE = int(os.getenv("LLM_CONTEXT_SIZE", "4096"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))

# Chemins du projet
DATA_DIR = BASE_DIR / "data"
COURSES_DIR = DATA_DIR / "courses"
REFERENTIALS_DIR = DATA_DIR / "referentials"
BENCHMARKS_DIR = DATA_DIR / "benchmarks"

DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "eduforge.db"

EXPORTS_DIR = BASE_DIR / "exports"
RESULTS_DIR = BASE_DIR / "results"
CAPTURES_DIR = BASE_DIR / "captures"
