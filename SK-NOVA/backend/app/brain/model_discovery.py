"""Discover public model metadata without downloading model weights.

Hugging Face Hub is a catalogue, not a free inference server. Discovery results are
metadata only; inference requires an explicitly configured provider endpoint.
"""
from __future__ import annotations

import httpx

HUB_API = "https://huggingface.co/api/models"
OPEN_LICENSES = {
    "apache-2.0", "mit", "bsd-2-clause", "bsd-3-clause",
    "cc-by-4.0", "cc-by-sa-4.0", "openrail",
}


def _license(item: dict) -> str | None:
    card = item.get("cardData") or {}
    value = card.get("license")
    if isinstance(value, str):
        return value.lower()
    for tag in item.get("tags") or []:
        if isinstance(tag, str) and tag.startswith("license:"):
            return tag.split(":", 1)[1].lower()
    return None


async def search_public_models(query: str = "", limit: int = 20) -> list[dict]:
    params = {
        "pipeline_tag": "text-generation",
        "sort": "downloads",
        "direction": "-1",
        "limit": max(1, min(limit, 50)),
        "full": "true",
    }
    if query.strip():
        params["search"] = query.strip()[:120]
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            response = await client.get(HUB_API, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("Public model catalogue is temporarily unavailable.") from exc

    results = []
    for item in payload if isinstance(payload, list) else []:
        if item.get("private") or item.get("gated"):
            continue
        license_id = _license(item)
        tags = item.get("tags") or []
        results.append({
            "id": item.get("modelId") or item.get("id"),
            "pipeline": "text-generation",
            "license": license_id,
            "license_allowlisted": license_id in OPEN_LICENSES,
            "downloads": item.get("downloads", 0),
            "likes": item.get("likes", 0),
            "last_modified": item.get("lastModified"),
            "library": item.get("library_name"),
            "gguf": "gguf" in tags,
            "gated": False,
            "inference_ready": False,
            "source": "Hugging Face Hub metadata",
        })
    return results
