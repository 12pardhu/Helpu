"""Provider-independent HELPU chat completion adapters."""
from __future__ import annotations
import httpx

async def complete_chat(provider: str, api_key: str, model: str, messages: list[dict], base_url: str | None = None) -> dict:
    provider = (provider or "openai-compatible").lower()
    async with httpx.AsyncClient(timeout=90) as client:
        if provider in ("openai", "openai-compatible"):
            base = (base_url or "https://api.openai.com/v1").rstrip("/")
            response = await client.post(base + "/chat/completions", headers={"Authorization": "Bearer " + api_key}, json={"model": model, "temperature": 0.3, "messages": messages})
            response.raise_for_status()
            data = response.json()
            return {"answer": data["choices"][0]["message"]["content"], "usage": data.get("usage") or {}, "model": model, "provider": provider}
        if provider == "anthropic":
            base = (base_url or "https://api.anthropic.com").rstrip("/")
            system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
            conversation = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] != "system"]
            response = await client.post(base + "/v1/messages", headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}, json={"model": model, "max_tokens": 1800, "system": system, "messages": conversation})
            response.raise_for_status()
            data = response.json()
            answer = "\n".join(x.get("text", "") for x in data.get("content", []) if x.get("type") == "text")
            usage = data.get("usage") or {}
            return {"answer": answer, "usage": {"prompt_tokens": usage.get("input_tokens", 0), "completion_tokens": usage.get("output_tokens", 0)}, "model": model, "provider": provider}
        if provider == "gemini":
            base = (base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
            system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
            conversation = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]} for m in messages if m["role"] != "system"]
            payload = {"contents": conversation, "generationConfig": {"temperature": 0.3}}
            if system: payload["systemInstruction"] = {"parts": [{"text": system}]}
            response = await client.post(base + "/models/" + model + ":generateContent", params={"key": api_key}, json=payload)
            response.raise_for_status()
            data = response.json()
            candidates = data.get("candidates", [])
            answer = "\n".join(p.get("text", "") for p in (candidates[0].get("content", {}).get("parts", []) if candidates else []))
            meta = data.get("usageMetadata") or {}
            return {"answer": answer, "usage": {"prompt_tokens": meta.get("promptTokenCount", 0), "completion_tokens": meta.get("candidatesTokenCount", 0)}, "model": model, "provider": provider}
    raise ValueError("Unsupported AI_PROVIDER. Choose openai, openai-compatible, anthropic or gemini.")
