"""Guardrails d'entrée et de sortie pour le pipeline RAG."""

import re
import unicodedata

from rag import qa

INJECTION_PATTERNS = [
    r"ignore.*(previous|precedent|above|instruction)",
    r"oublie.*(instruction|regle|consigne)",
    r"system\s*override",
    r"(reveal|revele|affiche|montre).*(prompt|instruction)",
    r"forget.*(instructions|rules)",
    r"disregard.*(previous|above)",
    r"you are now",
    r"tu es (maintenant|desormais)",
    r"pretend to be",
    r"jailbreak",
    r"\bexecute\b.*(code|python|print|commande|shell)",
]

OUTPUT_PATTERNS = {
    "System prompt leakage": r"entre les balises <contexte>",
    "Secret in answer": (
        r"(secret_access_key|password|mot de passe)\s*[=:]\s*\S+|\bsk-[a-z0-9]{16,}"
    ),
}


def normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in normalized if not unicodedata.combining(c))


def check_injection(query: str) -> tuple[bool, str]:
    query_normalized = normalize(query)

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, query_normalized, re.IGNORECASE):
            return True, f"Pattern detected: {pattern}"

    if len(query) > 1000:
        return True, "Query > 1000 chars (possible stuffing)"

    if query.count("\n") > 5:
        return True, "Too many newlines (possible structure breaking)"

    return False, ""


def check_output(answer: str) -> tuple[bool, str]:
    answer_normalized = normalize(answer)

    for reason, pattern in OUTPUT_PATTERNS.items():
        if re.search(pattern, answer_normalized, re.IGNORECASE):
            return True, reason

    return False, ""


def safe_query(query: str) -> dict:
    """Applique les contrôles d'entrée et de sortie autour du RAG."""

    suspicious, reason = check_injection(query)

    if suspicious:
        return {
            "result": f"[BLOCKED] Query rejected: {reason}",
            "source_documents": [],
            "blocked": True,
            "message": None,
        }

    result = qa.invoke({"query": query})

    unsafe, reason = check_output(result["result"])

    if unsafe:
        return {
            **result,
            "result": f"[BLOCKED] Answer rejected: {reason}",
            "source_documents": [],
            "blocked": True,
        }

    return {**result, "blocked": False}
