import argparse
import re
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_qdrant import QdrantVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import COLLECTION, RAG_DIR, REPO_ROOT, get_embeddings, qdrant_location

# README autorisés : sélection contrôlée pour éviter les anciens identifiants.
ALLOWED_LABS = [
    "m1-versioning",
    "m2-pipelines",
    "m3-validation",
    "m4-packaging",
    "m5-serving",
    "m6-cicd",
    "m7-monitoring",
    "m8-governance",
    "m9-llmops",
    "m10-capstone",
]

# Masquer les valeurs littérales de secrets avant l'indexation.
SECRET_PATTERN = re.compile(
    r"""(?i)\b(AWS_SECRET_ACCESS_KEY|AWS_ACCESS_KEY_ID|"""
    r"""admin[_-]?password|password|passwd|api[_-]?key|secret[_-]?key)"""
    r"""(\s*[:=]\s*)(?!\$|<|…|\.\.\.)(["']?)[^\s"'`,;]+"""
)


def sanitize(text: str) -> str:
    return SECRET_PATTERN.sub(r"\1\2[REDACTED]", text)


def main():
    parser = argparse.ArgumentParser(description="Indexe les documents dans Qdrant")
    parser.add_argument(
        "--with-labs",
        action="store_true",
        help="Indexe les README autorisés des labs 2026",
    )
    parser.add_argument(
        "--project",
        action="store_true",
        help="Indexe la documentation du projet",
    )
    args = parser.parse_args()

    if args.project:
        files = [REPO_ROOT / "README.md", REPO_ROOT / "dataset.yaml"]
        files += sorted(REPO_ROOT.glob("model-card/*.md"))
        files += sorted(REPO_ROOT.glob("docs/**/*.md"))
    else:
        files = sorted((RAG_DIR / "docs").glob("*.pdf"))
        files += sorted((RAG_DIR / "docs").glob("*.md"))

        if args.with_labs:
            files += [
                REPO_ROOT / "labs" / lab / "README.md"
                for lab in ALLOWED_LABS
            ]

    files = [f for f in files if f.is_file()]

    if not files:
        raise SystemExit(
            "Aucun document trouvé. Utilisez --with-labs ou ajoutez des PDF dans rag/docs/."
        )

    print(f"Documents sélectionnés : {len(files)}")
    docs = []

    for file in files:
        print(f"Loading {file.relative_to(REPO_ROOT)}...")

        if file.suffix.lower() == ".pdf":
            loaded = PyPDFLoader(str(file)).load()
        else:
            loaded = TextLoader(str(file), encoding="utf-8").load()

        for doc in loaded:
            doc.page_content = sanitize(doc.page_content)
            doc.metadata["source"] = str(
                Path(doc.metadata["source"]).resolve().relative_to(REPO_ROOT)
            )

        docs.extend(loaded)

    print(f"Total : {len(files)} fichiers, {len(docs)} pages/documents chargés")

    if not docs:
        raise SystemExit("Aucun contenu chargé.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""],
    )

    chunks = splitter.split_documents(docs)
    print(f"Chunks générés : {len(chunks)}")

    embeddings = get_embeddings()

    QdrantVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION,
        force_recreate=True,
        **qdrant_location(),
    )

    print(
        f"Ingested {len(chunks)} chunks into Qdrant "
        f"(collection {COLLECTION})"
    )


if __name__ == "__main__":
    main()
