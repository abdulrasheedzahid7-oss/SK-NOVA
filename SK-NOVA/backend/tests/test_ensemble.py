import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from app.brain.ensemble import EnsembleClient


class FakePrimary:
    def __init__(self):
        self.chat = AsyncMock(return_value={"choices": [{"message": {"content": "primary"}}]})


@pytest.mark.asyncio
async def test_single_strategy_uses_primary():
    primary = FakePrimary()
    client = EnsembleClient(primary)
    result = await client.chat({"messages": [], "nova_strategy": "single"})
    assert result["choices"][0]["message"]["content"] == "primary"
    primary.chat.assert_awaited_once()


@pytest.mark.asyncio
async def test_no_providers_uses_primary():
    primary = FakePrimary()
    with patch("app.brain.ensemble.configured_providers", return_value=[]):
        result = await EnsembleClient(primary).chat({"messages": []})
    assert result["choices"][0]["message"]["content"] == "primary"


@pytest.mark.asyncio
async def test_parallel_candidates_report_no_false_consensus():
    primary = FakePrimary()
    providers = [
        {"id": "a", "base_url": "https://a.example/v1", "api_key": "", "model": "a"},
        {"id": "b", "base_url": "https://b.example/v1", "api_key": "", "model": "b"},
    ]

    class Response:
        def __init__(self, name):
            self.name = name
        def raise_for_status(self):
            pass
        def json(self):
            return {"model": self.name, "choices": [{"message": {"content": self.name}}]}

    class Client:
        def __init__(self, *args, **kwargs):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
        async def post(self, url, **kwargs):
            return Response("a" if "a.example" in url else "b")

    with patch("app.brain.ensemble.configured_providers", return_value=providers), patch("app.brain.ensemble.httpx.AsyncClient", Client):
        result = await EnsembleClient(primary).chat({"messages": [], "nova_strategy": "ensemble"})
    assert result["nova"]["strategy"] == "ensemble"
    assert result["nova"]["consensus"] is False
    assert len(result["nova"]["candidates"]) == 2
    assert result["choices"][0]["message"]["content"] == "a"
    primary.chat.assert_not_awaited()


@pytest.mark.asyncio
async def test_all_provider_failures_fall_back_to_primary():
    primary = FakePrimary()
    providers = [{"id": "broken", "base_url": "https://bad.example/v1", "api_key": "", "model": "bad"}]

    class Client:
        def __init__(self, *args, **kwargs):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
        async def post(self, *args, **kwargs):
            raise RuntimeError("offline")

    with patch("app.brain.ensemble.configured_providers", return_value=providers), patch("app.brain.ensemble.httpx.AsyncClient", Client):
        result = await EnsembleClient(primary).chat({"messages": [], "nova_strategy": "ensemble"})
    assert result["choices"][0]["message"]["content"] == "primary"
    primary.chat.assert_awaited_once()


def test_invalid_strategy_is_rejected():
    client = EnsembleClient(FakePrimary())
    with pytest.raises(ValueError):
        asyncio.run(client.chat({"nova_strategy": "unknown"}))
