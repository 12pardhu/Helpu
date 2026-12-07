"""Vector and lexical document chunk ranking."""
from __future__ import annotations
import json
from .embeddings import cosine_similarity

def rank_embedded(chunks, query_vector: list[float], limit: int = 6) -> list[dict]:
    ranked = []
    for chunk in chunks:
        if not chunk.embedding:
            continue
        try:
            vector = json.loads(chunk.embedding)
            score = cosine_similarity(query_vector, vector)
        except Exception:
            continue
        ranked.append({"document_id": chunk.document_id, "filename": chunk.filename, "chunk_index": chunk.chunk_index, "text": chunk.content, "score": round(score, 6)})
    return sorted(ranked, key=lambda x: x["score"], reverse=True)[:limit]
