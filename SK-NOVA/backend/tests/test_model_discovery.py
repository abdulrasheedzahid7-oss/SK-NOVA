from unittest.mock import AsyncMock, patch

import pytest

from app.brain.model_discovery import search_public_models


@pytest.mark.asyncio
async def test_search_returns_metadata_without_claiming_inference_ready():
    payload = [
        {"modelId": "org/open-model", "private": False, "gated": False,
         "cardData": {"license": "apache-2.0"}, "tags": ["gguf"],
         "downloads": 100, "likes": 5, "lastModified": "2026-01-01"},
        {"modelId": "org/gated", "private": False, "gated": True},
        {"modelId": "org/private", "private": True, "gated": False},
    ]

    class Response:
        def raise_for_status(self):
            pass
        def json(self):
            return payload

    class Client:
        def __init__(self, *args, **kwargs):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
        async def get(self, *args, **kwargs):
            return Response()

    with patch("app.brain.model_discovery.httpx.AsyncClient", Client):
        rows = await search_public_models("open", 10)
    assert len(rows) == 1
    assert rows[0]["id"] == "org/open-model"
    assert rows[0]["license_allowlisted"] is True
    assert rows[0]["gguf"] is True
    assert rows[0]["inference_ready"] is False


@pytest.mark.asyncio
async def test_limit_is_bounded():
    seen = {}
    class Response:
        def raise_for_status(self): pass
        def json(self): return []
    class Client:
        def __init__(self, *args, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def get(self, url, params=None):
            seen.update(params)
            return Response()
    with patch("app.brain.model_discovery.httpx.AsyncClient", Client):
        await search_public_models("", 500)
    assert seen["limit"] == 50
