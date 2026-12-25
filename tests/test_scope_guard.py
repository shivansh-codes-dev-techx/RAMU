import sys
import os
import pytest
from unittest.mock import AsyncMock

# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../backend')))

# Now the imports should work
from app.services.scope_guard import ScopeGuard

@pytest.mark.asyncio
async def test_agricultural_accepted():
    mock_provider = AsyncMock()
    guard = ScopeGuard(mock_provider)
    result = await guard.check_scope("गेहूं की बुवाई कैसे करें")
    assert result.classification == "IN_SCOPE"

@pytest.mark.asyncio
async def test_programming_rejected():
    mock_provider = AsyncMock()
    mock_provider.generate_response.return_value = '{"classification": "OUT_OF_SCOPE", "reason": "Not farming", "confidence": 0.9}'
    guard = ScopeGuard(mock_provider)
    result = await guard.check_scope("Explain Python tuples")
    assert result.classification == "OUT_OF_SCOPE"
