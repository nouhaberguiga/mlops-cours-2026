"""Configuration du tracing Phoenix pour le pipeline RAG."""

import os

from phoenix.otel import register
from openinference.instrumentation.langchain import LangChainInstrumentor


def setup_tracing():
    """Configure Phoenix et instrumente LangChain."""

    if os.getenv("PHOENIX_TRACING", "0") != "1":
        print("Phoenix tracing désactivé.")
        return None

    tracer_provider = register(
        project_name="mlops-rag",
        endpoint="http://localhost:6006/v1/traces",
    )

    LangChainInstrumentor().instrument(
        tracer_provider=tracer_provider
    )

    print("Phoenix tracing activé.")
    return tracer_provider
