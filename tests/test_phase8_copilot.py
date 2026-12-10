import asyncio
import uuid
import httpx

from helpu import app, SessionDB, Message
from helpu_services.intelligence import response_style_guidance, classify_question, interview_continuation_guidance


async def req(method, path, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)


def auth():
    email = f"phase8-{uuid.uuid4().hex}@example.com"
    created = asyncio.run(req("POST", "/api/v1/auth/register", json={
        "email": email, "full_name": "Phase Eight QA", "password": "correct-horse-battery"
    }))
    assert created.status_code == 201
    return {"Authorization": "Bearer " + created.json()["access_token"]}


def test_star_style_aliases_all_resolve_to_star_guidance():
    expected = response_style_guidance("star")
    assert "Situation, Task, Action and Result" in expected
    assert response_style_guidance("STAR method") == expected
    assert response_style_guidance("STAR format") == expected
    assert response_style_guidance("situation task action result") == expected


def test_contextual_follow_up_detection_and_guidance():
    history = [
        {"role": "user", "content": "How did you improve API performance?"},
        {"role": "assistant", "content": "I profiled the endpoint and added caching."}
    ]
    result = classify_question("What about cache invalidation?", " ".join(x["content"] for x in history))
    assert result["is_question"] is True
    assert result["is_follow_up"] is True
    guidance = interview_continuation_guidance("What about cache invalidation?", history)
    assert "INTERVIEW CONTINUATION" in guidance
    assert "preserve the selected response style" in guidance


def test_follow_up_api_returns_three_questions_from_latest_interview_answer(monkeypatch):
    import helpu
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    captured = {}

    async def fake_complete(provider, key, model, messages, base=None):
        captured["prompt"] = messages[1]["content"]
        return {
            "answer": "1. How did you validate the performance improvement?\n2. What trade-off did caching introduce?\n3. How would you monitor this in production?",
            "usage": {"prompt_tokens": 12, "completion_tokens": 24},
            "model": "test-model",
            "provider": "openai"
        }

    monkeypatch.setattr(helpu, "complete_chat", fake_complete)
    owner = auth()
    created = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={
        "title": "API interview", "session_type": "interview"
    }))
    session_id = created.json()["id"]
    db = SessionDB()
    try:
        db.add(Message(session_id=session_id, role="user", content="How did you improve API performance?"))
        db.add(Message(session_id=session_id, role="assistant", content="I profiled the endpoint and added caching."))
        db.commit()
    finally:
        db.close()

    result = asyncio.run(req("POST", "/api/v1/ai/follow-ups", headers=owner, json={
        "prompt": "Suggest next questions", "mode": "interview", "style": "STAR format", "session_id": session_id
    }))
    assert result.status_code == 200
    assert len(result.json()["questions"]) == 3
    assert result.json()["questions"][0] == "How did you validate the performance improvement?"
    assert "I profiled the endpoint and added caching." in captured["prompt"]


def test_follow_up_api_is_account_scoped(monkeypatch):
    owner = auth()
    other = auth()
    created = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={
        "title": "Private interview", "session_type": "interview"
    }))
    denied = asyncio.run(req("POST", "/api/v1/ai/follow-ups", headers=other, json={
        "prompt": "Suggest next questions", "mode": "interview", "session_id": created.json()["id"]
    }))
    assert denied.status_code == 404


def test_follow_up_api_requires_an_existing_answer():
    owner = auth()
    created = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={
        "title": "Empty interview", "session_type": "interview"
    }))
    response = asyncio.run(req("POST", "/api/v1/ai/follow-ups", headers=owner, json={
        "prompt": "Suggest next questions", "mode": "interview", "session_id": created.json()["id"]
    }))
    assert response.status_code == 409


def test_non_stream_ai_response_returns_resume_source_reference(monkeypatch):
    import helpu
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AI_PROVIDER", "openai")

    async def fake_complete(*args, **kwargs):
        return {"answer": "I have used Python in backend development.", "usage": {}, "model": "test-model", "provider": "openai"}

    monkeypatch.setattr(helpu, "complete_chat", fake_complete)
    owner = auth()
    uploaded = asyncio.run(req("POST", "/api/v1/resumes", headers=owner, files={
        "file": ("candidate-resume.txt", b"Alex Example\\nTECHNICAL SKILLS\\nPython", "text/plain")
    }))
    assert uploaded.status_code == 201
    result = asyncio.run(req("POST", "/api/v1/ai/ask", headers=owner, json={
        "prompt": "What backend skill is listed in my resume?",
        "mode": "interview",
        "style": "interview-ready",
        "resume_id": uploaded.json()["id"]
    }))
    assert result.status_code == 200
    assert any(source["filename"] == "candidate-resume.txt" and source["type"] == "resume" for source in result.json()["sources"])
