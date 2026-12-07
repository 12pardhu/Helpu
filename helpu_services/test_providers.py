import asyncio
import pytest
from helpu_services.providers import complete_chat

def test_unsupported_provider_is_rejected_without_network():
    with pytest.raises(ValueError, match="Unsupported AI_PROVIDER"):
        asyncio.run(complete_chat("not-a-provider", "key", "model", []))
