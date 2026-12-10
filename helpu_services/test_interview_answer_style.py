from helpu_services.intelligence import response_style_guidance


def test_interview_answer_is_short_spoken_and_single_question_focused():
    guidance = response_style_guidance("interview-ready")
    assert "70–110 words" in guidance
    assert "one answer" in guidance
    assert "Stop after the answer" in guidance


def test_star_answer_is_compact_and_does_not_invent_details():
    guidance = response_style_guidance("star")
    assert "90–130 words" in guidance
    assert "Situation, Task, Action and Result" in guidance
    assert "Never invent" in guidance
