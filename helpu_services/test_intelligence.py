from helpu_services.intelligence import classify_question, extract_resume_fields, retrieve, split_text

def test_question_detection_classifies_direct_technical_question():
    out = classify_question("How would you design a scalable microservices API?")
    assert out["is_question"] is True
    assert out["kind"] == "technical"

def test_question_detection_ignores_plain_statement():
    assert classify_question("We deployed the service yesterday.")["is_question"] is False

def test_split_text_overlap_and_empty():
    assert split_text("") == []
    chunks = split_text("word " * 600, size=300, overlap=30)
    assert len(chunks) > 1

def test_retrieval_ranks_relevant_document():
    docs = [{"id": 1, "filename": "resume.txt", "content": "Python FastAPI PostgreSQL microservices"}]
    assert retrieve("FastAPI PostgreSQL", docs)[0]["document_id"] == 1

def test_resume_extraction_is_evidence_based():
    data = extract_resume_fields("Alex Example\nalex@example.com\nTECHNICAL SKILLS\nPython, FastAPI, PostgreSQL\nEDUCATION\nBSc Computer Science")
    assert data["name"] == "Alex Example"
    assert data["email"] == "alex@example.com"
    assert "Python" in data["skills"]
    assert data["needs_review"] is True


def test_contextual_follow_up_is_detected_without_question_mark():
    out = classify_question("What about caching", "We are designing a scalable microservices architecture")
    assert out["is_question"] is True
    assert out["kind"] == "technical"
    assert out["reason"] == "contextual follow-up"


def test_response_styles_are_explicit_and_evidence_safe():
    from helpu_services.intelligence import response_style_guidance
    star = response_style_guidance("star")
    assert "Situation, Task, Action" in star and "Result" in star
    assert "Never invent" in star
    concise = response_style_guidance("concise")
    assert "2 to 4 short sentences" in concise
    assert "step by step" in response_style_guidance("detailed")

def test_unknown_response_style_uses_safe_interview_default():
    from helpu_services.intelligence import response_style_guidance
    assert response_style_guidance("unknown") == response_style_guidance("interview-ready")
