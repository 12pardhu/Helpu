from helpu_services.coding import coding_interview_guidance


def test_coding_interview_guidance_covers_core_answer_sections():
    guidance = coding_interview_guidance().lower()
    for section in ("restate the problem", "approach", "readable", "edge cases", "complexity", "tests"):
        assert section in guidance


def test_coding_interview_guidance_does_not_claim_execution():
    guidance = coding_interview_guidance().lower()
    assert "never claim code was executed" in guidance
