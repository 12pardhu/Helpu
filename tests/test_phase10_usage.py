from helpu_services.usage import audio_allowance_seconds, remaining_allowance_seconds


def test_free_audio_trial_defaults_to_thirty_minutes():
    assert audio_allowance_seconds("free", {}) == 30 * 60


def test_audio_allowance_can_be_configured_per_plan():
    assert audio_allowance_seconds("free", {"FREE_TRIAL_AUDIO_MINUTES": "12"}) == 12 * 60
    assert audio_allowance_seconds("pro", {"PRO_AUDIO_MINUTES": "240"}) == 240 * 60


def test_invalid_audio_allowance_uses_safe_default_and_negative_is_clamped():
    assert audio_allowance_seconds("free", {"FREE_TRIAL_AUDIO_MINUTES": "bad"}) == 30 * 60
    assert audio_allowance_seconds("free", {"FREE_TRIAL_AUDIO_MINUTES": "-2"}) == 0


def test_remaining_audio_allowance_never_goes_below_zero():
    assert remaining_allowance_seconds(1800, 500) == 1300
    assert remaining_allowance_seconds(1800, 2000) == 0
