import httpx
from ..config import settings

class BrainUnavailable(RuntimeError):
    pass

class ModelClient:
    async def chat(self, payload):
        if payload.get("stream"):
            raise ValueError("Streaming is not implemented yet.")
        url = settings.model_base_url.rstrip("/") + "/chat/completions"
        headers = {}
        if settings.model_api_key:
            headers["Authorization"] = "Bearer " + settings.model_api_key
        try:
            async with httpx.AsyncClient(timeout=settings.model_timeout_seconds) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict) or not isinstance(data.get("choices"), list):
                    raise ValueError("Invalid model-server response")
                return data
        except (httpx.HTTPError, ValueError) as exc:
            raise BrainUnavailable("Model server unavailable. Configure MODEL_BASE_URL and run an OpenAI-compatible inference server.") from exc
