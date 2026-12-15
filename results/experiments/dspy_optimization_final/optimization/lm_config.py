import os

import dspy


MODEL_NAME = "qwen2.5:3b"

OLLAMA_BASE_URL = os.environ.get(
    "OLLAMA_BASE_URL",
    "http://172.25.0.1:11434"
).rstrip("/")


def create_lm(
    temperature: float = 0.0,
    max_tokens: int = 512
):

    return dspy.LM(
        model=f"openai/{MODEL_NAME}",
        model_type="chat",
        engine="lm15",
        api_base=f"{OLLAMA_BASE_URL}/v1",
        api_key="ollama",
        temperature=temperature,
        max_tokens=max_tokens,
        cache=False,
        num_retries=0,
        timeout=180
    )
