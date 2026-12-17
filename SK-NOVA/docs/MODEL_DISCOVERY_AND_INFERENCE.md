# NOVA Model Discovery and Inference

## What the integration does

- `GET /v1/model-catalog/search?q=...` searches public Hugging Face text-generation model metadata.
- It returns model IDs, license metadata, download counts, GGUF availability, and whether a license is on the small allowlist.
- It does not download model weights.
- It does not imply a model has a free hosted inference endpoint.
- `POST /v1/chat/completions` supports `strategy: auto | single | ensemble`.
- The ensemble calls only endpoints explicitly listed in `NOVA_PROVIDERS_JSON`; the configured primary model remains the fallback.
- The current candidate selection chooses the first successful configured provider. It does not yet run a judge model or claim consensus.

## Configure callable providers

Set `NOVA_PROVIDERS_JSON` in the backend deployment environment. Example shape (replace with endpoints and credentials you control):

```json
[
  {
    "id": "provider-a",
    "base_url": "https://YOUR-OPENAI-COMPATIBLE-ENDPOINT/v1",
    "api_key": "YOUR_SECRET",
    "model": "MODEL_ID",
    "enabled": true
  }
]
```

Set `NOVA_MAX_PARALLEL` to a value from 1 to 5. Provider keys must be stored as deployment secrets, never committed to GitHub or sent to browser clients.

## Why discovery and inference are separate

A public model repository is a downloadable checkpoint, not a running inference server. GitHub repositories and GitHub Actions do not automatically host arbitrary GPU inference. A model becomes callable only when a compatible inference endpoint or compute worker is provisioned. Many model licenses permit use but do not guarantee free hosted inference. Review each model card and license individually.

## GitHub-only source workflow

Keep Python source, model manifests, evaluation scripts, and workflow definitions in GitHub. Keep large checkpoints out of normal Git history. Use external model/object storage for weights and a GPU inference host for serving. GitHub Actions can run tests and orchestrate jobs, but should not be treated as a persistent GPU server.

## Current implementation status

Implemented in this branch:
- Public Hugging Face metadata discovery endpoint.
- Configurable OpenAI-compatible provider registry.
- Bounded parallel requests to configured providers.
- Primary model fallback.
- Strategy field in chat request.

Not implemented yet:
- Automatic free inference endpoint discovery or guaranteed free model execution.
- Model weight download, hosting, or training.
- A judge model / semantic consensus.
- Web UI strategy selector and model catalog page.
- Streaming, cancellation, provider health dashboard, and Android client.

Do not advertise the system as querying every public model. It queries only configured inference providers; the catalogue endpoint only discovers metadata.
