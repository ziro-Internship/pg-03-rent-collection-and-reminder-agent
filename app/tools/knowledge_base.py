"""Local document retrieval for the PG-03 Rent Collection Agent."""

import re
from pathlib import Path

KNOWLEDGE_DIR = Path(__file__).parent.parent / "knowledge"

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "what",
    "when", "where", "how", "why", "who", "do", "does",
    "did", "can", "could", "would", "should", "i", "my",
    "me", "we", "our", "you", "your", "it", "to", "of",
    "in", "on", "for", "and", "or", "with", "about",
    "please", "tell", "explain"
}


def tokenize(text: str) -> set[str]:
    """Convert text into searchable terms."""
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    return {word for word in words if word not in STOP_WORDS}


def split_into_chunks(text: str, chunk_size: int = 700) -> list[str]:
    """Split a document into manageable text chunks."""
    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n")
        if paragraph.strip()
    ]

    chunks = []
    current = ""

    for paragraph in paragraphs:
        if len(current) + len(paragraph) > chunk_size and current:
            chunks.append(current)
            current = ""

        current += paragraph + "\n"

    if current.strip():
        chunks.append(current.strip())

    return chunks


def retrieve_documents(query: str, top_k: int = 3) -> dict:
    """Retrieve relevant passages from local knowledge documents."""

    if not query.strip():
        return {
            "success": False,
            "message": "Search query cannot be empty.",
            "results": [],
        }

    if not KNOWLEDGE_DIR.exists():
        return {
            "success": False,
            "message": "Knowledge directory does not exist.",
            "results": [],
        }

    query_terms = tokenize(query)

    if not query_terms:
        return {
            "success": False,
            "message": "No searchable terms found in the query.",
            "results": [],
        }

    candidates = []

    for file_path in KNOWLEDGE_DIR.glob("*.txt"):
        try:
            text = file_path.read_text(encoding="utf-8")
        except OSError:
            continue

        for chunk_number, chunk in enumerate(split_into_chunks(text)):
            chunk_terms = tokenize(chunk)

            if not chunk_terms:
                continue

            matched_terms = query_terms.intersection(chunk_terms)

            if not matched_terms:
                continue

            score = len(matched_terms) / len(query_terms)

            candidates.append({
                "source": file_path.name,
                "chunk": chunk_number,
                "score": round(score, 3),
                "content": chunk,
            })

    
    # Sort all matching chunks by relevance.
    candidates.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    # Select the best matching chunk from each document first.
    results = []
    selected_sources = set()

    for item in candidates:
        source = item["source"]

        if source not in selected_sources:
            results.append(item)
            selected_sources.add(source)

    # Fill remaining slots with additional relevant chunks.
    limit = max(1, min(top_k, 5))

    selected_ids = {
        (item["source"], item["chunk"])
        for item in results
    }

    for item in candidates:
        if len(results) >= limit:
            break

        item_id = (item["source"], item["chunk"])

        if item_id not in selected_ids:
            results.append(item)
            selected_ids.add(item_id)

    return {
        "success": bool(results),
        "query": query,
        "result_count": len(results),
        "results": results,
        "message": (
            "Relevant document passages found."
            if results
            else "No relevant document passages found."
        ),
    }
