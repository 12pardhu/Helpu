"""Embedding providers for HELPU document retrieval."""
from __future__ import annotations
import os
import httpx

async def embed_texts(texts: list[str]) -> list[list[float]] | None:
    if not texts:
        return []
    provider = os.getenv("EMBEDDING_PROVIDER", "openai").lower()
    key = os.getenv("EMBEDDING_API_KEY") or (os.getenv("GEMINI_API_KEY") if provider == "gemini" else os.getenv("OPENAI_API_KEY") or os.getenv("AI_API_KEY"))
    if not key:
        return None
    vectors: list[list[float]] = []
    async with httpx.AsyncClient(timeout=90) as client:
        for offset in range(0, len(texts), 64):
            batch = texts[offset:offset + 64]
            if provider in ("openai", "openai-compatible"):
                base = (os.getenv("EMBEDDING_BASE_URL") or os.getenv("OPENAI_BASE_URL") or os.getenv("AI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
                response = await client.post(base + "/embeddings", headers={"Authorization": "Bearer " + key}, json={"model": os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"), "input": batch})
                response.raise_for_status()
                data = response.json().get("data", [])
                vectors.extend([item["embedding"] for item in sorted(data, key=lambda x: x.get("index", 0))])
            elif provider == "gemini":
                base = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
                model = os.getenv("EMBEDDING_MODEL", "text-embedding-004")
                for text in batch:
                    response = await client.post(base + "/models/" + model + ":embedContent", params={"key": key}, json={"content": {"parts": [{"text": text}]}})
                    response.raise_for_status()
                    vectors.append(response.json()["embedding"]["values"])
            else:
                raise ValueError("Unsupported EMBEDDING_PROVIDER. Choose openai or gemini.")
    return vectors

def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or len(a) != len(b):
        return 0.0
    dot = sum(x*y for x,y in zip(a,b))
    na = sum(x*x for x in a) ** 0.5
    nb = sum(y*y for y in b) ** 0.5
    return dot / (na*nb) if na and nb else 0.0
