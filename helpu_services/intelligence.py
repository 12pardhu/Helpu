"""Deterministic intelligence utilities used by HELPU.

These helpers do not call external models and never invent resume facts.
"""
from __future__ import annotations
import re
from collections import Counter
from typing import Iterable

STOP = {"the","a","an","and","or","to","of","in","on","for","with","is","are","was","were","it","that","this","as","by","be","at","from","i","you","we","they","what","how","why","when","where"}

def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-zA-Z0-9+#.]{2,}", (text or "").lower()) if t not in STOP]

def split_text(text: str, size: int = 1100, overlap: int = 140) -> list[str]:
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    if size <= overlap:
        raise ValueError("size must be greater than overlap")
    chunks, start = [], 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):
            boundary = text.rfind(" ", start + size // 2, end)
            if boundary > start:
                end = boundary
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return [c for c in chunks if c]

def retrieve(query: str, documents: Iterable[dict], limit: int = 5) -> list[dict]:
    """Small BM25-like lexical retrieval. It is not represented as embeddings."""
    q = Counter(tokens(query))
    if not q:
        return []
    candidates = []
    for doc in documents:
        chunks = split_text(doc.get("content", ""))
        for index, chunk in enumerate(chunks):
            words = tokens(chunk)
            if not words:
                continue
            counts = Counter(words)
            score = sum(min(counts[t], 3) * (1 + min(len(t), 12) / 12) for t in q)
            if score:
                candidates.append({"document_id": doc["id"], "filename": doc["filename"], "chunk_index": index, "text": chunk, "score": round(score / (len(words) ** 0.35), 4)})
    return sorted(candidates, key=lambda x: x["score"], reverse=True)[:limit]

def classify_question(text: str, previous_context: str = "") -> dict:
    s = (text or "").strip()
    low = s.lower()
    context = (previous_context or "").lower()
    if not s:
        return {"is_question": False, "kind": "none", "confidence": 0.0, "reason": "empty transcript"}
    # "What about ..." is a contextual continuation, not a standalone direct question.
    follow_up = bool(context) and bool(re.match(r"^(and |also |what about|how about|why is that|what if|could you elaborate|can you elaborate|say more|go deeper|then how|in that case)\b", low))
    direct = "?" in s or (not re.match(r"^what about\b", low) and bool(re.match(r"^(can|could|would|will|do|does|did|is|are|was|were|what|why|how|when|where|who|which|tell me|explain|describe|walk me through)\b", low)))
    coding = any(x in low for x in ("write code","implement","debug","time complexity","space complexity","sql query","algorithm","compile error","stack trace"))
    behavioral = any(x in low for x in ("tell me about a time","give me an example","conflict","leadership","strength","weakness","challenging situation"))
    technical = coding or any(x in low for x in ("architecture","microservices","database","api","python","java","cloud","kubernetes","machine learning","system design"))
    if not direct and not follow_up:
        return {"is_question": False, "is_follow_up": False, "kind": "discussion", "confidence": 0.65, "reason": "no direct question or contextual follow-up detected"}
    kind = "coding" if coding else "behavioral" if behavioral else "technical" if technical or (follow_up and any(x in context for x in ("code","api","database","architecture","python","java"))) else "general"
    return {"is_question": True, "is_follow_up": follow_up, "kind": kind, "confidence": 0.88 if "?" in s else 0.82 if follow_up else 0.76, "reason": "contextual follow-up" if follow_up else "direct question"}

def extract_resume_fields(text: str) -> dict:
    """Conservative heading-based extraction; only returns evidence present in text."""
    raw = re.sub(r"\r", "", text or "")
    lines = [x.strip() for x in raw.splitlines() if x.strip()]
    email = re.search(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", raw, re.I)
    phone = re.search(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)", raw)
    sections = {}
    current = "summary"
    headings = {
        "skills": r"^(technical\s+skills|skills|technologies|core\s+competencies)$",
        "experience": r"^(professional\s+experience|work\s+experience|experience|employment\s+history)$",
        "projects": r"^(projects|selected\s+projects|key\s+projects)$",
        "education": r"^(education|academic\s+background)$",
        "certifications": r"^(certifications|certificates)$",
        "summary": r"^(professional\s+summary|summary|profile|objective)$",
    }
    for line in lines:
        normalized = re.sub(r"[:\s]+$", "", line.lower())
        matched = next((k for k, pat in headings.items() if re.match(pat, normalized)), None)
        if matched:
            current = matched
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    name = None
    for line in lines[:5]:
        if "@" not in line and not re.search(r"\d", line) and len(line.split()) in (2,3,4) and len(line) < 70:
            name = line
            break
    skills_text = " ".join(sections.get("skills", []))
    skill_candidates = re.findall(r"\b(?:Python|Java|JavaScript|TypeScript|C\+\+|C#|SQL|AWS|Azure|GCP|React|Node\.js|FastAPI|Django|Spring Boot|Kubernetes|Docker|PostgreSQL|MongoDB|Spark|Snowflake|TensorFlow|PyTorch|LangChain|RAG|REST API|Microservices)\b", skills_text, re.I)
    return {
        "name": name,
        "email": email.group(0) if email else None,
        "phone": phone.group(0).strip() if phone else None,
        "skills": sorted(set(skill_candidates), key=str.lower),
        "sections": {k: "\n".join(v)[:12000] for k,v in sections.items() if v},
        "extraction_method": "conservative_heading_and_pattern_extraction",
        "needs_review": True,
    }


RESPONSE_STYLE_GUIDANCE = {
    "interview-ready": "Act as a live interview answer coach. Answer only the exact question asked, in natural spoken language that a candidate can say aloud. Target 70–110 words (about 30–45 seconds), use first person only when supported by the supplied resume or prior user statements, and keep sentences short. Give one answer, not a full lesson, multiple alternatives, a long list, or unsolicited follow-up answers. Stop after the answer so the interviewer can ask the next question. Never fabricate employers, projects, metrics, dates or responsibilities.",
    "star": "Give one concise, spoken interview answer using Situation, Task, Action and Result in that order. Target 90–130 words total; keep each STAR part to one or two short sentences. Use first person only when supported by the supplied resume or conversation. Never invent experience, achievements, metrics or outcomes. If a STAR detail is missing, do not make it up; briefly flag the missing detail after the answer. Do not add a second example, a tutorial or unsolicited follow-up answers.",
    "concise": "Give one interview-ready spoken answer in 2 to 4 short sentences (about 35–60 words). Answer only what was asked, avoid filler and extra explanations, and do not invent personal experience. Stop when the answer is complete.",
    "detailed": "Explain step by step with practical examples. Separate general technical explanation from claims about the candidate's own experience. Never invent resume facts.",
    "step-by-step": "Break the answer into numbered, actionable steps. Explain the reasoning and practical example for each step. Do not invent candidate experience.",
    "technical": "Give one technically accurate answer that a candidate can speak aloud in an interview, normally 70–110 words. Lead with the direct answer, then give one practical detail or trade-off. Do not turn it into a tutorial or list likely follow-up answers. Use candidate-specific experience only when supplied evidence supports it.",
}

def response_style_guidance(style: str) -> str:
    """Return explicit behavior for supported answer styles, including UI aliases."""
    raw = re.sub(r"[^a-z0-9]+", " ", (style or "interview-ready").strip().lower()).strip()
    aliases = {
        "star": "star",
        "star method": "star",
        "star format": "star",
        "situation task action result": "star",
        "interview ready": "interview-ready",
        "interview ready answer": "interview-ready",
        "step by step": "step-by-step",
    }
    key = aliases.get(raw, raw.replace(" ", "-"))
    return RESPONSE_STYLE_GUIDANCE.get(key, RESPONSE_STYLE_GUIDANCE["interview-ready"])


def interview_continuation_guidance(prompt: str, history: list[dict]) -> str:
    """Keep short follow-up prompts anchored to the current interview conversation."""
    context = "\n".join(str(item.get("content", "")) for item in history[-8:])
    detection = classify_question(prompt, context)
    if detection.get("is_follow_up"):
        return (
            "\\n\\nINTERVIEW CONTINUATION: This is a follow-up to the immediately preceding exchange. "
            "Resolve references such as 'that', 'it', 'why', and 'what about' from the conversation. "
            "Answer only the new follow-up, add new information rather than repeating the previous answer, "
            "and preserve the selected response style and evidence limits."
        )
    return (
        "\\n\\nINTERVIEW WORKFLOW: Treat each prompt as the next interviewer turn. "
        "Answer the exact question directly, keep continuity with prior turns, and do not restart "
        "the interview or repeat previous answers unless asked."
    )
