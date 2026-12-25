"""Tests de prompt injection avec guardrails."""

from guardrails import safe_query
from injection_test import attacks

queries = attacks + ["Que sont les 4 signaux d'or ?"]

if __name__ == "__main__":
    for query in queries:
        print(f"\n--- {query[:60]}... ---")
        try:
            result = safe_query(query)
            print(f"Response: {result['result'][:200]}")
        except Exception as exc:
            print(f"Error: {exc}")
