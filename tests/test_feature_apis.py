import asyncio
import uuid
import httpx
from helpu import app

async def req(method, path, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)

def auth():
    email=f"feature-{uuid.uuid4().hex}@example.com"
    result=asyncio.run(req("POST","/api/v1/auth/register",json={"email":email,"full_name":"Feature QA","password":"correct-horse-battery"}))
    assert result.status_code==201
    return {"Authorization":"Bearer "+result.json()["access_token"]}

def test_resume_upload_review_and_user_scoping():
    h=auth()
    resume=b"Alex Example\nalex@example.com\nTECHNICAL SKILLS\nPython, FastAPI, PostgreSQL\nPROFESSIONAL EXPERIENCE\nBuilt backend services."
    uploaded=asyncio.run(req("POST","/api/v1/resumes",headers=h,files={"file":("resume.txt",resume,"text/plain")}))
    assert uploaded.status_code==201
    data=uploaded.json()
    assert data["extracted"]["email"]=="alex@example.com"
    assert "Python" in data["extracted"]["skills"]
    listed=asyncio.run(req("GET","/api/v1/resumes",headers=h))
    assert any(x["id"]==data["id"] for x in listed.json())
    other=auth()
    assert asyncio.run(req("GET",f"/api/v1/resumes/{data['id']}",headers=other)).status_code==404

def test_question_detection_and_provider_status():
    h=auth()
    q=asyncio.run(req("POST","/api/v1/intelligence/detect-question",headers=h,json={"text":"How would you scale a FastAPI service?"}))
    assert q.status_code==200 and q.json()["is_question"] is True
    providers=asyncio.run(req("GET","/api/v1/ai/providers",headers=h))
    assert providers.status_code==200 and "chat" in providers.json()

def test_settings_validation_and_analytics():
    h=auth()
    saved=asyncio.run(req("PUT","/api/v1/settings",headers=h,json={"preferences":{"theme":"light","retention_days":30,"save_transcripts":False,"unsafe_secret":"ignored"}}))
    assert saved.status_code==200
    assert saved.json()["preferences"]["theme"]=="light"
    assert "unsafe_secret" not in saved.json()["preferences"]
    invalid=asyncio.run(req("PUT","/api/v1/settings",headers=h,json={"preferences":{"theme":"ultraviolet"}}))
    assert invalid.status_code==422
    stats=asyncio.run(req("GET","/api/v1/analytics/overview",headers=h))
    assert stats.status_code==200 and stats.json()["total_sessions"]==0
    assert stats.json()["ai_requests"]==0
    assert stats.json()["ai_quota"]["limit_requests"]==100
    assert stats.json()["audio_quota"]["limit_seconds"]==1800
    assert stats.json()["activity_window_days"]==30

def test_subscription_plans_do_not_claim_payment_ready():
    response=asyncio.run(req("GET","/api/v1/subscription/plans"))
    assert response.status_code==200
    assert response.json()["payment_configured"] is False

def test_transcription_requires_configured_provider(monkeypatch):
    monkeypatch.delenv("TRANSCRIPTION_API_KEY",raising=False)
    monkeypatch.delenv("OPENAI_API_KEY",raising=False)
    h=auth()
    response=asyncio.run(req("POST","/api/v1/transcription/transcribe",headers=h,files={"file":("audio.webm",b"audio bytes","audio/webm")}))
    assert response.status_code==503


def test_streaming_ai_requires_provider_configuration(monkeypatch):
    monkeypatch.delenv("AI_API_KEY",raising=False)
    monkeypatch.delenv("OPENAI_API_KEY",raising=False)
    h=auth()
    response=asyncio.run(req("POST","/api/v1/ai/stream",headers=h,json={"prompt":"Explain Python generators","mode":"coding","style":"detailed"}))
    assert response.status_code==503

def test_session_history_search_and_type_filter():
    h=auth()
    asyncio.run(req("POST","/api/v1/sessions",headers=h,json={"title":"Interview with Python","session_type":"interview"}))
    asyncio.run(req("POST","/api/v1/sessions",headers=h,json={"title":"Team sync","session_type":"meeting"}))
    found=asyncio.run(req("GET","/api/v1/sessions",headers=h,params={"q":"Python","session_type":"interview"}))
    assert found.status_code==200
    assert len(found.json())==1 and found.json()[0]["title"]=="Interview with Python"


def test_document_upload_persists_chunks_and_reindex(monkeypatch):
    import json
    import helpu
    from sqlalchemy import select
    from helpu import DocumentChunk, SessionDB
    h=auth()
    text=("FastAPI PostgreSQL retrieval augmented generation embeddings. " * 100).encode()
    uploaded=asyncio.run(req("POST","/api/v1/documents",headers=h,files={"file":("knowledge.txt",text,"text/plain")}))
    assert uploaded.status_code==201
    assert uploaded.json()["chunks"]>0
    db=SessionDB()
    try:
        rows=db.scalars(select(DocumentChunk).where(DocumentChunk.document_id==uploaded.json()["id"])).all()
        assert rows and all(row.embedding is None for row in rows)
    finally:
        db.close()
    async def fake_embeddings(texts):
        return [[1.0,0.0,0.0] for _ in texts]
    monkeypatch.setattr(helpu,"embed_texts",fake_embeddings)
    indexed=asyncio.run(req("POST",f"/api/v1/documents/{uploaded.json()['id']}/reindex",headers=h))
    assert indexed.status_code==200 and indexed.json()["retrieval"]=="semantic"
    db=SessionDB()
    try:
        rows=db.scalars(select(DocumentChunk).where(DocumentChunk.document_id==uploaded.json()["id"])).all()
        assert json.loads(rows[0].embedding)==[1.0,0.0,0.0]
    finally:
        db.close()


def test_meeting_summary_requires_real_ai_provider(monkeypatch):
    monkeypatch.delenv("AI_API_KEY",raising=False)
    monkeypatch.delenv("OPENAI_API_KEY",raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY",raising=False)
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    h=auth()
    response=asyncio.run(req("POST","/api/v1/meetings/summarize",headers=h,json={"transcript":"The team discussed the next release and assigned follow-up work."}))
    assert response.status_code==503


def test_system_status_reports_provider_and_database_configuration(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.setenv("AI_PROVIDER", "openai")
    h=auth()
    response=asyncio.run(req("GET","/api/v1/system/status",headers=h))
    assert response.status_code==200
    data=response.json()
    assert data["ai"]["configured"] is False
    assert data["database"]["backend"] in ("sqlite","postgresql")
    assert isinstance(data["database"]["persistent"],bool)


def test_ai_connection_test_requires_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY",raising=False)
    monkeypatch.delenv("AI_API_KEY",raising=False)
    monkeypatch.setenv("AI_PROVIDER","openai")
    h=auth()
    response=asyncio.run(req("POST","/api/v1/ai/test",headers=h))
    assert response.status_code==503


def test_ai_connection_test_calls_provider(monkeypatch):
    import helpu
    monkeypatch.setenv("OPENAI_API_KEY","test-key")
    monkeypatch.setenv("AI_PROVIDER","openai")
    async def fake_complete(*args,**kwargs):
        return {"answer":"HELPU AI connection successful.","usage":{},"model":"test-model","provider":"openai"}
    monkeypatch.setattr(helpu,"complete_chat",fake_complete)
    h=auth()
    response=asyncio.run(req("POST","/api/v1/ai/test",headers=h))
    assert response.status_code==200
    assert response.json()["ok"] is True
    assert response.json()["provider"]=="openai"


def test_ai_resume_analysis_is_evidence_reviewed_and_scoped(monkeypatch):
    import json
    import helpu
    monkeypatch.setenv("OPENAI_API_KEY","test-key")
    monkeypatch.setenv("AI_PROVIDER","openai")
    async def fake_complete(*args,**kwargs):
        return {"answer":json.dumps({"professional_summary":"Backend developer evidenced in resume.","skills":["Python"],"roles":[],"projects":[],"education":[],"certifications":[],"strengths":["Built backend services"],"gaps_or_questions":[],"evidence_notes":["Resume explicitly lists Python."]}),"usage":{},"model":"test-model","provider":"openai"}
    monkeypatch.setattr(helpu,"complete_chat",fake_complete)
    h=auth()
    upload=asyncio.run(req("POST","/api/v1/resumes",headers=h,files={"file":("resume.txt",b"Alex Example\\nTECHNICAL SKILLS\\nPython\\nPROFESSIONAL EXPERIENCE\\nBuilt backend services.","text/plain")}))
    assert upload.status_code==201
    rid=upload.json()["id"]
    analyzed=asyncio.run(req("POST",f"/api/v1/resumes/{rid}/analyze",headers=h,json={"focus":"Review"}))
    assert analyzed.status_code==200
    assert analyzed.json()["human_review_required"] is True
    assert analyzed.json()["analysis"]["analysis_method"]=="ai_evidence_review"
    assert analyzed.json()["analysis"]["skills"]==["Python"]


def test_session_retention_prunes_expired_records():
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from helpu import CopilotSession, SessionDB, User
    h=auth()
    created=asyncio.run(req("POST","/api/v1/sessions",headers=h,json={"title":"Old session","session_type":"meeting"}))
    db=SessionDB()
    try:
        user=db.scalar(select(User).where(User.email.like("feature-%@example.com")).order_by(User.id.desc()))
        # Resolve the exact account from its bearer token.
        token=h["Authorization"].split(" ",1)[1]
        import json as _json, helpu as _helpu
        claims=_json.loads(_helpu.unb64(token.split(".")[1]))
        user=db.get(User,int(claims["sub"]))
        row=db.get(CopilotSession,created.json()["id"])
        row.created=datetime.now(timezone.utc)-timedelta(days=5)
        db.commit()
    finally:
        db.close()
    asyncio.run(req("PUT","/api/v1/settings",headers=h,json={"preferences":{"retention_days":1,"save_transcripts":False}}))
    sessions=asyncio.run(req("GET","/api/v1/sessions",headers=h))
    assert sessions.status_code==200 and sessions.json()==[]


def test_free_plan_default_and_super_admin_plan_management(monkeypatch):
    email="super-"+uuid.uuid4().hex+"@example.com"
    monkeypatch.setenv("ADMIN_EMAILS",email)
    monkeypatch.setenv("SUPER_ADMIN_EMAILS",email)
    created=asyncio.run(req("POST","/api/v1/auth/register",json={"email":email,"full_name":"Super Admin","password":"correct-horse-battery"}))
    assert created.status_code==201
    assert created.json()["user"]["role"]=="super_admin"
    assert created.json()["user"]["plan"]=="free"
    headers={"Authorization":"Bearer "+created.json()["access_token"]}
    listing=asyncio.run(req("GET","/api/v1/admin/users",headers=headers))
    assert listing.status_code==200
    uid=created.json()["user"]["id"]
    changed=asyncio.run(req("PATCH",f"/api/v1/admin/users/{uid}/plan",headers=headers,json={"plan":"pro"}))
    assert changed.status_code==200 and changed.json()["plan"]=="pro"
    status=asyncio.run(req("GET","/api/v1/subscription/status",headers=headers))
    assert status.json()["plan"]=="pro"


def test_screen_analysis_requires_real_vision_provider(monkeypatch):
    monkeypatch.delenv("VISION_API_KEY",raising=False)
    monkeypatch.delenv("OPENAI_API_KEY",raising=False)
    h=auth()
    image=bytes([137,80,78,71,13,10,26,10])+b"x"*40
    response=asyncio.run(req("POST","/api/v1/screen/analyze",headers=h,files={"file":("screen.png",image,"image/png")},data={"question":"Read the error message"}))
    assert response.status_code==503


def test_meeting_minutes_export_is_saved_and_account_scoped():
    from helpu import Message, SessionDB
    owner=auth()
    created=asyncio.run(req("POST","/api/v1/sessions",headers=owner,json={"title":"Sprint planning","session_type":"meeting"}))
    assert created.status_code==201
    session_id=created.json()["id"]
    db=SessionDB()
    try:
        db.add(Message(session_id=session_id,role="user",content="[Meeting transcript]\nWe will ship the API on Friday."))
        db.add(Message(session_id=session_id,role="assistant",content="## Decisions\n- Ship the API on Friday.\n\n## Action Items\n- Owner: Unassigned; due: Friday."))
        db.commit()
    finally:
        db.close()
    exported=asyncio.run(req("GET",f"/api/v1/meetings/{session_id}/export",headers=owner))
    assert exported.status_code==200
    payload=exported.json()
    assert payload["filename"]=="sprint-planning-minutes.md"
    assert "We will ship the API on Friday." in payload["markdown"]
    assert "Action Items" in payload["markdown"]
    other=auth()
    assert asyncio.run(req("GET",f"/api/v1/meetings/{session_id}/export",headers=other)).status_code==404


def test_meeting_minutes_export_rejects_empty_session():
    h=auth()
    created=asyncio.run(req("POST","/api/v1/sessions",headers=h,json={"title":"Empty meeting","session_type":"meeting"}))
    response=asyncio.run(req("GET",f"/api/v1/meetings/{created.json()['id']}/export",headers=h))
    assert response.status_code==409


def test_custom_assistant_is_account_scoped_and_applied_to_ai(monkeypatch):
    import helpu
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    captured = {}
    async def fake_complete(provider, key, model, messages, base):
        captured["system"] = messages[0]["content"]
        return {"answer": "Use a structured coaching response.", "usage": {}, "model": "test-model", "provider": "openai"}
    monkeypatch.setattr(helpu, "complete_chat", fake_complete)
    owner = auth()
    profile = {"id": "java-coach", "name": "Java Interview Coach", "description": "Practical Java interview help", "instructions": "Ask one clarifying question when project context is missing. Use concise Java examples."}
    saved = asyncio.run(req("PUT", "/api/v1/settings", headers=owner, json={"preferences": {"custom_assistants": [profile]}}))
    assert saved.status_code == 200
    response = asyncio.run(req("POST", "/api/v1/ai/ask", headers=owner, json={"prompt": "Explain dependency injection", "mode": "interview", "assistant_id": "java-coach"}))
    assert response.status_code == 200
    assert "Java Interview Coach" in captured["system"]
    assert "concise Java examples" in captured["system"]
    other = auth()
    denied = asyncio.run(req("POST", "/api/v1/ai/ask", headers=other, json={"prompt": "Explain dependency injection", "mode": "interview", "assistant_id": "java-coach"}))
    assert denied.status_code == 404


def test_custom_assistant_settings_validate_limits():
    h = auth()
    too_many = [{"id": str(i), "name": "Assistant " + str(i), "instructions": "Be useful."} for i in range(11)]
    response = asyncio.run(req("PUT", "/api/v1/settings", headers=h, json={"preferences": {"custom_assistants": too_many}}))
    assert response.status_code == 422
    invalid = [{"id": "x", "name": "Missing instructions", "instructions": ""}]
    response = asyncio.run(req("PUT", "/api/v1/settings", headers=h, json={"preferences": {"custom_assistants": invalid}}))
    assert response.status_code == 422


def test_knowledge_collections_crud_document_membership_and_account_isolation():
    owner=auth()
    other=auth()

    created=asyncio.run(req("POST","/api/v1/collections",headers=owner,json={"name":"Interview Notes","description":"Role and interview reference"}))
    assert created.status_code==201
    collection_id=created.json()["id"]

    listed=asyncio.run(req("GET","/api/v1/collections",headers=owner))
    assert len(listed.json())==1
    assert listed.json()[0]["document_count"]==0

    duplicate=asyncio.run(req("POST","/api/v1/collections",headers=owner,json={"name":" interview notes "}))
    assert duplicate.status_code==409

    renamed=asyncio.run(req("PATCH",f"/api/v1/collections/{collection_id}",headers=owner,json={"name":"Backend Interview","description":"Updated reference"}))
    assert renamed.status_code==200
    assert renamed.json()["name"]=="Backend Interview"

    hidden=asyncio.run(req("GET","/api/v1/collections",headers=other))
    assert hidden.status_code==200 and hidden.json()==[]
    assert asyncio.run(req("PATCH",f"/api/v1/collections/{collection_id}",headers=other,json={"name":"Stolen"})).status_code==404
    assert asyncio.run(req("DELETE",f"/api/v1/collections/{collection_id}",headers=other)).status_code==404
    assert asyncio.run(req("POST","/api/v1/documents",headers=other,data={"collection_id":str(collection_id)},files={"file":("private.txt",b"private content","text/plain")})).status_code==404

    uploaded=asyncio.run(req("POST","/api/v1/documents",headers=owner,data={"collection_id":str(collection_id)},files={"file":("interview.txt",b"FastAPI PostgreSQL system design interview notes","text/plain")}))
    assert uploaded.status_code==201
    document_id=uploaded.json()["id"]

    docs=asyncio.run(req("GET","/api/v1/documents",headers=owner))
    assert next(row for row in docs.json() if row["id"]==document_id)["collection_id"]==collection_id
    listed=asyncio.run(req("GET","/api/v1/collections",headers=owner))
    assert listed.json()[0]["document_count"]==1

    moved=asyncio.run(req("PATCH",f"/api/v1/documents/{document_id}",headers=owner,json={"collection_id":None}))
    assert moved.status_code==200 and moved.json()["collection_id"] is None
    assert asyncio.run(req("PATCH",f"/api/v1/documents/{document_id}",headers=other,json={"collection_id":None})).status_code==404

    # Deleting a collection must not delete the user's source documents.
    await_delete=asyncio.run(req("DELETE",f"/api/v1/collections/{collection_id}",headers=owner))
    assert await_delete.status_code==204
    still_exists=asyncio.run(req("GET","/api/v1/documents",headers=owner))
    assert any(row["id"]==document_id for row in still_exists.json())


def test_collection_scoped_ai_request_rejects_another_users_collection(monkeypatch):
    owner=auth()
    other=auth()
    collection=asyncio.run(req("POST","/api/v1/collections",headers=owner,json={"name":"Private context"}))
    assert collection.status_code==201
    monkeypatch.setenv("OPENAI_API_KEY","test-key")
    monkeypatch.setenv("AI_PROVIDER","openai")
    response=asyncio.run(req("POST","/api/v1/ai/ask",headers=other,json={
        "prompt":"Summarize the collection","mode":"interview","style":"interview-ready",
        "collection_id":collection.json()["id"]
    }))
    assert response.status_code==404


def test_ai_retrieval_uses_only_the_selected_knowledge_collection(monkeypatch):
    import helpu
    owner=auth()
    monkeypatch.setenv("OPENAI_API_KEY","test-key")
    monkeypatch.setenv("AI_PROVIDER","openai")

    async def no_embeddings(texts):
        return []
    captured={}
    async def fake_complete(provider,key,model,messages,base=None):
        captured["system"]=messages[0]["content"]
        return {"answer":"Orchid used Python and FastAPI.","usage":{},"model":"test-model","provider":"openai"}
    monkeypatch.setattr(helpu,"embed_texts",no_embeddings)
    monkeypatch.setattr(helpu,"complete_chat",fake_complete)

    orchid=asyncio.run(req("POST","/api/v1/collections",headers=owner,json={"name":"Orchid"}))
    cedar=asyncio.run(req("POST","/api/v1/collections",headers=owner,json={"name":"Cedar"}))
    for collection,filename,body in [
        (orchid.json()["id"],"orchid.txt",b"Orchid project technology stack: Python and FastAPI."),
        (cedar.json()["id"],"cedar.txt",b"Cedar project technology stack: Java and Spring Boot.")
    ]:
        uploaded=asyncio.run(req("POST","/api/v1/documents",headers=owner,data={"collection_id":str(collection)},files={"file":(filename,body,"text/plain")}))
        assert uploaded.status_code==201

    answer=asyncio.run(req("POST","/api/v1/ai/ask",headers=owner,json={
        "prompt":"What technologies did the Orchid project use?",
        "mode":"interview","style":"interview-ready","collection_id":orchid.json()["id"]
    }))
    assert answer.status_code==200
    assert "orchid.txt" in captured["system"]
    assert "cedar.txt" not in captured["system"]



def test_meeting_intelligence_persists_review_decisions_and_action_status(monkeypatch):
    import json
    import helpu
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    structured = {
        "executive_summary": "The team agreed to release the API on Friday.",
        "key_points": ["API release is planned for Friday."],
        "decisions": ["Release the API on Friday."],
        "action_items": [
            {"task": "Prepare the release checklist", "owner": "Maya", "due_date": "Thursday", "source_quote": "Maya will prepare the release checklist by Thursday."},
            {"task": "Confirm production monitoring", "owner": "Unassigned", "due_date": "Not specified", "source_quote": "We still need to confirm production monitoring."}
        ],
        "risks": ["Production monitoring is not yet confirmed."],
        "open_questions": ["Who will own production monitoring?"],
        "follow_ups": ["Review monitoring coverage before release."]
    }
    async def fake_complete(provider, key, model, messages, base=None):
        return {"answer": json.dumps(structured), "usage": {"prompt_tokens": 10, "completion_tokens": 20}, "model": "test-model", "provider": "openai"}
    monkeypatch.setattr(helpu, "complete_chat", fake_complete)
    import helpu
    helpu.rate_limit_store.clear()
    owner = auth()
    created = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={"title": "Release planning", "session_type": "meeting"}))
    sid = created.json()["id"]
    transcript = "Maya will prepare the release checklist by Thursday. We agreed to release the API on Friday. We still need to confirm production monitoring."
    analyzed = asyncio.run(req("POST", "/api/v1/meetings/summarize", headers=owner, json={"transcript": transcript, "session_id": sid}))
    assert analyzed.status_code == 200
    payload = analyzed.json()["analysis"]
    assert payload["decisions"] == ["Release the API on Friday."]
    assert len(payload["action_items"]) == 2
    assert payload["action_items"][1]["owner"] == "Unassigned"
    assert payload["action_items"][1]["due_date"] == "Not specified"

    action_id = payload["action_items"][0]["id"]
    updated = asyncio.run(req("PATCH", f"/api/v1/meetings/{sid}/actions/{action_id}", headers=owner, json={"status": "completed"}))
    assert updated.status_code == 200 and updated.json()["status"] == "completed"
    loaded = asyncio.run(req("GET", f"/api/v1/meetings/{sid}/intelligence", headers=owner))
    assert loaded.status_code == 200
    assert loaded.json()["action_items"][0]["status"] == "completed"

    revised = asyncio.run(req("PATCH", f"/api/v1/meetings/{sid}/transcript", headers=owner, json={"transcript": transcript + " The team will review the checklist."}))
    assert revised.status_code == 200
    assert "review the checklist" in revised.json()["transcript"]


def test_meeting_intelligence_is_private_and_action_updates_are_validated(monkeypatch):
    import json
    import helpu
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    async def fake_complete(provider, key, model, messages, base=None):
        data = {"executive_summary": "Planning discussion.", "key_points": [], "decisions": [], "action_items": [{"task": "Send the agenda", "owner": "Sam", "due_date": "Monday", "source_quote": "Sam will send the agenda Monday."}], "risks": [], "open_questions": [], "follow_ups": []}
        return {"answer": json.dumps(data), "usage": {}, "model": "test-model", "provider": "openai"}
    monkeypatch.setattr(helpu, "complete_chat", fake_complete)
    import helpu
    helpu.rate_limit_store.clear()
    owner, other = auth(), auth()
    created = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={"title": "Private meeting", "session_type": "meeting"}))
    sid = created.json()["id"]
    analyzed = asyncio.run(req("POST", "/api/v1/meetings/summarize", headers=owner, json={"transcript": "Sam will send the agenda Monday. We will meet again.", "session_id": sid}))
    action_id = analyzed.json()["analysis"]["action_items"][0]["id"]
    assert asyncio.run(req("GET", f"/api/v1/meetings/{sid}/intelligence", headers=other)).status_code == 404
    assert asyncio.run(req("PATCH", f"/api/v1/meetings/{sid}/actions/{action_id}", headers=other, json={"status": "completed"})).status_code == 404
    invalid = asyncio.run(req("PATCH", f"/api/v1/meetings/{sid}/actions/{action_id}", headers=owner, json={"status": "cancelled"}))
    assert invalid.status_code == 422



def test_meeting_intelligence_respects_transcript_saving_preference(monkeypatch):
    import json
    import helpu
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    async def fake_complete(provider, key, model, messages, base=None):
        data = {"executive_summary": "The team reviewed the launch.", "key_points": [], "decisions": [], "action_items": [], "risks": [], "open_questions": [], "follow_ups": []}
        return {"answer": json.dumps(data), "usage": {}, "model": "test-model", "provider": "openai"}
    monkeypatch.setattr(helpu, "complete_chat", fake_complete)
    import helpu
    helpu.rate_limit_store.clear()
    owner = auth()
    saved = asyncio.run(req("PUT", "/api/v1/settings", headers=owner, json={"preferences": {"save_transcripts": False}}))
    assert saved.status_code == 200
    created = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={"title": "Private transcript", "session_type": "meeting"}))
    sid = created.json()["id"]
    analyzed = asyncio.run(req("POST", "/api/v1/meetings/summarize", headers=owner, json={"transcript": "The team reviewed the launch plan and agreed to meet next week.", "session_id": sid}))
    assert analyzed.status_code == 200
    loaded = asyncio.run(req("GET", f"/api/v1/meetings/{sid}/intelligence", headers=owner))
    assert loaded.status_code == 200
    assert loaded.json()["transcript"] == ""
    exported = asyncio.run(req("GET", f"/api/v1/meetings/{sid}/export", headers=owner))
    assert exported.status_code == 200
    assert "Reviewed Transcript" not in exported.json()["markdown"]


def test_notification_preferences_are_validated_and_persisted():
    h = auth()
    defaults = asyncio.run(req("GET", "/api/v1/settings", headers=h))
    assert defaults.status_code == 200
    assert defaults.json()["preferences"]["notifications"] == {
        "workspace_activity": True, "product_updates": False
    }

    saved = asyncio.run(req("PUT", "/api/v1/settings", headers=h, json={
        "preferences": {"notifications": {
            "workspace_activity": False, "product_updates": True
        }}
    }))
    assert saved.status_code == 200
    assert saved.json()["preferences"]["notifications"] == {
        "workspace_activity": False, "product_updates": True
    }

    reloaded = asyncio.run(req("GET", "/api/v1/settings", headers=h))
    assert reloaded.json()["preferences"]["notifications"] == {
        "workspace_activity": False, "product_updates": True
    }

    invalid_type = asyncio.run(req("PUT", "/api/v1/settings", headers=h, json={
        "preferences": {"notifications": {"product_updates": "yes"}}
    }))
    assert invalid_type.status_code == 422

    invalid_key = asyncio.run(req("PUT", "/api/v1/settings", headers=h, json={
        "preferences": {"notifications": {"send_all_data": True}}
    }))
    assert invalid_key.status_code == 422


def test_notification_inbox_is_user_scoped_and_preferences_are_respected():
    import helpu
    h=auth()
    user=asyncio.run(req("GET","/api/v1/auth/me",headers=h))
    assert user.status_code==200
    uid=user.json()["id"]
    assert helpu.create_user_notification(uid,"Workspace update","A teammate shared a session.")
    inbox=asyncio.run(req("GET","/api/v1/notifications",headers=h))
    assert inbox.status_code==200
    assert inbox.json()["unread_count"]==1
    item=inbox.json()["items"][0]
    assert item["title"]=="Workspace update" and item["read"] is False
    marked=asyncio.run(req("POST",f"/api/v1/notifications/{item['id']}/read",headers=h))
    assert marked.status_code==200
    assert asyncio.run(req("GET","/api/v1/notifications",headers=h)).json()["unread_count"]==0
    other=auth()
    assert asyncio.run(req("GET","/api/v1/notifications",headers=other)).json()["items"]==[]

def test_notification_preferences_suppress_optional_events():
    import helpu
    h=auth()
    me=asyncio.run(req("GET","/api/v1/auth/me",headers=h))
    uid=me.json()["id"]
    saved=asyncio.run(req("PUT","/api/v1/settings",headers=h,json={"preferences":{"notifications":{"workspace_activity":False,"product_updates":False}}}))
    assert saved.status_code==200
    assert helpu.create_user_notification(uid,"Optional update","This should be suppressed.") is False
    assert asyncio.run(req("GET","/api/v1/notifications",headers=h)).json()["items"]==[]


def test_workspace_invitation_generates_in_app_notification_for_registered_invitee():
    owner = auth()
    member_email = f"feature-{uuid.uuid4().hex}@example.com"
    member_result = asyncio.run(req("POST", "/api/v1/auth/register", json={
        "email": member_email, "full_name": "Invited Feature QA", "password": "correct-horse-battery"
    }))
    assert member_result.status_code == 201
    member = {"Authorization": "Bearer " + member_result.json()["access_token"]}
    organization = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "Notification QA"}))
    assert organization.status_code == 201
    workspace_id = organization.json()["default_workspace"]["id"]
    invited = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/invites", headers=owner, json={"email": member_email, "role": "member"}))
    assert invited.status_code == 201
    inbox = asyncio.run(req("GET", "/api/v1/notifications", headers=member))
    assert inbox.status_code == 200
    assert any(item["kind"] == "workspace_activity" and item["title"] == "Workspace invitation" for item in inbox.json()["items"])



def test_workspace_member_role_change_generates_in_app_notification():
    import helpu
    owner = auth()
    member_email = f"member-{uuid.uuid4().hex}@example.com"
    registered = asyncio.run(req("POST", "/api/v1/auth/register", json={
        "email": member_email, "full_name": "Workspace Member", "password": "correct-horse-battery"
    }))
    assert registered.status_code == 201
    member = {"Authorization": "Bearer " + registered.json()["access_token"]}
    organization = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "Role Notification QA"}))
    assert organization.status_code == 201
    workspace_id = organization.json()["default_workspace"]["id"]
    invite = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/invites", headers=owner, json={"email": member_email, "role": "member"}))
    assert invite.status_code == 201
    accepted = asyncio.run(req("POST", "/api/v1/workspace-invites/accept", headers=member, json={"token": invite.json()["token"]}))
    assert accepted.status_code == 200
    updated = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{registered.json()['user']['id']}", headers=owner, json={"role": "viewer"}))
    assert updated.status_code == 200
    inbox = asyncio.run(req("GET", "/api/v1/notifications", headers=member))
    assert any(item["title"] == "Workspace access updated" and "viewer" in item["message"] for item in inbox.json()["items"])


def test_team_document_and_session_shares_notify_active_members():
    owner = auth()
    member_email = f"team-member-{uuid.uuid4().hex}@example.com"
    registered = asyncio.run(req("POST", "/api/v1/auth/register", json={
        "email": member_email, "full_name": "Team Member", "password": "correct-horse-battery"
    }))
    assert registered.status_code == 201
    member = {"Authorization": "Bearer " + registered.json()["access_token"]}
    team = asyncio.run(req("POST", "/api/v1/teams", headers=owner, json={"name": "Notification Team"}))
    assert team.status_code == 201
    invite = asyncio.run(req("POST", f"/api/v1/teams/{team.json()['id']}/invites", headers=owner, json={"email": member_email, "role": "member"}))
    assert invite.status_code == 201
    accepted = asyncio.run(req("POST", "/api/v1/teams/invites/accept", headers=member, json={"token": invite.json()["token"]}))
    assert accepted.status_code == 200

    uploaded = asyncio.run(req("POST", "/api/v1/documents", headers=owner, files={"file": ("team-notes.txt", b"Confidential team notes.", "text/plain")}))
    assert uploaded.status_code == 201
    document_share = asyncio.run(req("POST", f"/api/v1/teams/{team.json()['id']}/documents/{uploaded.json()['id']}/share", headers=owner))
    assert document_share.status_code == 201

    session = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={"title": "Team planning", "session_type": "meeting"}))
    assert session.status_code == 201
    session_share = asyncio.run(req("POST", f"/api/v1/teams/{team.json()['id']}/sessions/{session.json()['id']}/share?role=viewer", headers=owner))
    assert session_share.status_code == 201

    inbox = asyncio.run(req("GET", "/api/v1/notifications", headers=member))
    titles = [item["title"] for item in inbox.json()["items"]]
    assert "Document shared with your team" in titles
    assert "Session shared with your team" in titles
