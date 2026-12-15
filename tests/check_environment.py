import sys
import time
import importlib
import requests

from config import (
    APP_NAME,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    LLM_CONTEXT_SIZE,
)
from tools.llm import get_llm


def main():
    print("=" * 60)
    print("       EDUFORGE AI - VALIDATION DE L'ENVIRONNEMENT")
    print("=" * 60)

    print(f"Application : {APP_NAME}")
    print(f"Python      : {sys.version.split()[0]}")
    print(f"Serveur     : {OLLAMA_BASE_URL}")
    print(f"Modele      : {OLLAMA_MODEL}")
    print(f"Contexte    : {LLM_CONTEXT_SIZE} tokens")

    modules = [
        "ollama", "langchain", "langchain_ollama",
        "langgraph", "dspy", "pymupdf", "pptx",
        "pydantic", "dotenv", "requests", "sympy",
        "streamlit", "plotly", "docx", "pandas",
        "numpy", "pytest", "sqlite3"
    ]

    print("\n[1] Verification des dependances")

    for module in modules:
        importlib.import_module(module)

    print(f"[OK] {len(modules)}/{len(modules)} modules operationnels")

    print("\n[2] Verification de l'API Ollama")

    response = requests.get(
        f"{OLLAMA_BASE_URL}/api/tags",
        timeout=10
    )
    response.raise_for_status()

    models = [
        model["name"]
        for model in response.json()["models"]
    ]

    assert OLLAMA_MODEL in models, "Modele introuvable"

    print("[OK] Serveur Ollama accessible")
    print(f"[OK] Modele {OLLAMA_MODEL} disponible")

    print("\n[3] Test LangChain - Ollama")

    start = time.perf_counter()

    llm = get_llm()

    result = llm.invoke(
        "Explique en une phrase courte et claire "
        "le role d'un agent IA dans un systeme educatif."
    )

    duration = time.perf_counter() - start

    assert isinstance(result.content, str)
    assert result.content.strip(), "Reponse vide du LLM"

    print("[OK] Generation realisee avec succes")
    print(f"Temps de reponse : {duration:.2f} secondes")
    print(f"\nReponse du modele :\n{result.content}")

    print("\n" + "=" * 60)
    print("       ENVIRONNEMENT EDUFORGE AI VALIDE")
    print("=" * 60)


if __name__ == "__main__":
    main()
