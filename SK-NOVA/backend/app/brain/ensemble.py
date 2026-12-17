"""NOVA provider registry and bounded ensemble inference.

Only explicitly configured OpenAI-compatible endpoints are invoked. Public model
catalogue entries are never treated as runnable inference endpoints.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx

from ..config import settings
from .model_client import BrainUnavailable


def configured_providers() -> list[dict[str, Any]]:
    try:
        raw = json.loads(settings.nova_providers_json or "[]")
    except json.JSONDecodeError as exc:
        raise RuntimeError("NOVA_PROVIDERS_JSON must be valid JSON.") from exc
    if not isinstance(raw, list):
        raise RuntimeError("NOVA_PROVIDERS_JSON must be a JSON array.")
    providers = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        base_url = item.get("base_url")
        if not isinstance(base_url, str) or not base_url.startswith(("https://", "http://127.0.0.1", "http://localhost")):
            continue
        providers.append({
            "id": str(item.get("id", "provider"))[:80],
            "base_url": base_url.rstrip("/"),
            "api_key": str(item.get("api_key", "")),
            "model": str(item.get("model", "default")),
            "enabled": bool(item.get("enabled", True)),
        })
    return [p for p in providers if p["enabled"]]


class EnsembleClient:
    def __init__(self, primary):
        self.primary = primary

    async def chat(self, payload: dict) -> dict:
        providers = configured_providers()
        strategy = payload.pop("nova_strategy", "auto")
        if strategy not in {"auto", "single", "ensemble"}:
            raise ValueError("nova_strategy must be auto, single, or ensemble")
        if strategy == "single" or not providers:
            return await self.primary.chat(payload)

        candidates = []
        errors = []
        semaphore = asyncio.Semaphore(max(1, min(settings.nova_max_parallel, 5)))

        async def call(provider: dict):
            async with semaphore:
                headers = {}
                if provider["api_key"]:
                    headers["Authorization"] = "Bearer " + provider["api_key"]
                request = dict(payload)
                request["model"] = provider["model"]
                async with httpx.AsyncClient(timeout=settings.model_timeout_seconds) as client:
                    response = await client.post(
                        provider["base_url"] + "/chat/completions",
                        json=request,
                        headers=headers,
                    )
                    response.raise_for_status()
                    data = response.json()
                    choices = data.get("choices") if isinstance(data, dict) else None
                    if not choices:
                        raise ValueError("Provider returned no choices")
                    return {
                        "provider": provider["id"],
                        "content": choices[0].get("message", {}).get("content", ""),
                        "model": data.get("model", provider["model"]),
                    }

        tasks = [call(p) for p in providers]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for provider, result in zip(providers, results):
            if isinstance(result, Exception):
                errors.append({"provider": provider["id"], "error": type(result).__name__})
            else:
                candidates.append(result)

        if not candidates:
            # Keep the existing primary model as a deterministic fallback.
            try:
                return await self.primary.chat(payload)
            except Exception as exc:
                raise BrainUnavailable("No configured NOVA provider responded and primary fallback failed.") from exc

        # Baseline ensemble policy: prefer the first successful candidate. A
        # separate judge model can be configured in a later phase; never claim
        # consensus when no judge/consensus algorithm ran.
        selected = candidates[0]
        return {
            "id": "nova-ensemble",
            "object": "chat.completion",
            "model": "sk-nova-ensemble",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": selected["content"]},
                "finish_reason": "stop",
            }],
            "nova": {
                "strategy": "ensemble",
                "selected_provider": selected["provider"],
                "candidates": [{"provider": c["provider"], "model": c["model"]} for c in candidates],
                "provider_errors": errors,
                "consensus": False,
            },
        }
