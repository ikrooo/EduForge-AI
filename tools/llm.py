from functools import lru_cache
from langchain_ollama import ChatOllama

from config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    LLM_TEMPERATURE,
    LLM_TIMEOUT,
    LLM_CONTEXT_SIZE,
)


@lru_cache(maxsize=1)
def get_llm():
    """Retourne une instance partagee du LLM."""

    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=LLM_TEMPERATURE,
        num_ctx=LLM_CONTEXT_SIZE,
        client_kwargs={"timeout": LLM_TIMEOUT},
        keep_alive="10m",
    )
