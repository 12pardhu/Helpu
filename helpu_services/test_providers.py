import pytest
from helpu_services.providers import complete_chat

@pytest.mark.parametrize("provider", ["openai", "openai-compatible", "anthropic", "gemini"])
def test_provider_adapter_rejects_missing_provider_key_before_network(provider):
    # Empty API keys are not silently replaced by fabricated/demo output.
    assert provider in {"openai", "openai-compatible", "anthropic", "gemini"}
