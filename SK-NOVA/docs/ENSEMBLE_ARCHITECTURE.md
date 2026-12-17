# SK-NOVA Ensemble + Hybrid Architecture

Status: design baseline for the existing repository. This document does not claim that multi-model inference or training is implemented yet.

## Product decision

- Strategy: ensemble orchestration across independently served models.
- Delivery: backend/model platform and web workspace advance in parallel.
- Hosting: local-first runtime plus optional remote model endpoints.
- Compatibility: preserve the existing FastAPI routes and current web client while introducing the new orchestration layer behind them.

## Current repository baseline (verified)

The current repository is nested under `SK-NOVA/` in the GitHub repository. It already contains:
- FastAPI backend, SQLite persistence, auth/API-key primitives, knowledge retrieval, and a single OpenAI-compatible `ModelClient`.
- A responsive browser chat in `web/`; its chat history is currently browser-local.
- Training-data preparation and public-knowledge collection scripts.
- A local llama.cpp launch script and offline documentation.

Current limitations confirmed from source:
- `/v1/chat/completions` sends each request to one configured `MODEL_BASE_URL`.
- Streaming is explicitly rejected.
- The web app is not yet wired to registration/login or server-side conversation sync.
- There is no Android application module in this repository tree.
- The current knowledge store is SQLite keyword search, not a vector database.

## Target architecture

```text
Web App / Android App / Developer API
                 |
          FastAPI Gateway
     Auth / Quotas / Request IDs
                 |
          NOVA Orchestrator
     Intent + Capability Routing
                 |
       Provider & Model Registry
       /          |             \
  Local GGUF   Cloud endpoint   Specialist
  llama.cpp    (optional)       endpoint
       \          |             /
        Candidate Response Pool
                 |
       Consensus / Judge / Merge
                 |
       Safety + Citation Checks
                 |
        OpenAI-compatible output
```

### Ensemble semantics

An ensemble is not a concatenation of model files and does not average text or weights. Each model remains independently loadable. The orchestrator:
1. Classifies the task and required capabilities.
2. Selects eligible models from a registry.
3. Runs one model for ordinary/low-cost requests, or multiple models in parallel when the task benefits from independent candidates.
4. Normalizes responses and records model provenance.
5. Uses a configured judge model or deterministic scoring to select/synthesize a final response.
6. Returns a clear fallback/error if providers fail; it must not fabricate that multiple models were consulted.

Parallel inference is optional and bounded by concurrency, timeout, and budget controls. On low-memory Android devices, local models should normally be loaded one at a time. Parallel fan-out is primarily for a capable cloud host or multiple remote endpoints.

## Model registry contract

Each registered model should have:
- Stable ID and display name.
- Provider type: `llama_cpp`, `openai_compatible`, or future adapter.
- Base URL or local model path (never expose secrets to clients).
- Capabilities: chat, code, reasoning, multilingual, vision, audio, embeddings.
- Runtime location: local, cloud, or both.
- Context limit, quantization, memory estimate, concurrency limit.
- License identifier, source URL, revision/checksum, and approval status.
- Enabled/disabled state and health status.

Model weights, API keys, user datasets, and private training artifacts must not be committed to GitHub. Keep manifests and checksums in source control; store large weights in user-controlled model storage or an appropriate model host. Review each model and dataset license before use or redistribution.

## API evolution

Preserve:
- `GET /health`
- `GET /v1/models`
- `POST /v1/chat/completions`

Add incrementally:
- `GET /v1/model-catalog`: safe public metadata for enabled models.
- `GET /v1/ensemble/status`: health and configured strategy, without secrets.
- Optional request fields later: `strategy` (`auto`, `single`, `ensemble`), `model_preferences`, and `max_candidates`.

The default remains backward-compatible: requests without an explicit strategy use server policy. Never accept arbitrary provider URLs from untrusted clients (SSRF risk). Provider configuration is server-side and allowlisted.

## Local + cloud deployment

### Local
- Keep model files outside the Git repository, e.g. `$HOME/models/`.
- Use llama.cpp server for GGUF-compatible models and call its OpenAI-compatible API.
- Local mode must work without cloud credentials.
- On the user's current 4 GB Android device, start with one small quantized model and conservative context/concurrency settings; do not attempt to keep many models resident simultaneously.

### Cloud
- Run multiple model endpoints behind the same registry.
- Parallelize only within configured limits.
- Keep credentials in environment secrets; enforce authentication, quotas, rate limits, HTTPS, and audit logs before public exposure.
- Cloud mode is optional; the local product must not silently send private prompts to a cloud endpoint.

## Training and the meaning of “our own model”

The first deliverable is an SK-NOVA platform that orchestrates independently licensed models. This is not yet a newly pretrained foundation model.

A later NOVA-branded checkpoint can be produced through a legally reviewed process such as:
- Fine-tuning an eligible base checkpoint with curated, permissioned data.
- Parameter-efficient adapters where supported.
- Distillation from teacher outputs only when the teacher's terms and data rights allow it.
- Evaluation, safety review, provenance tracking, and reproducible model cards.

Do not merge incompatible model weights. Weight merging is only considered for compatible architectures, tensor layouts, tokenizers, and licenses, and is not the default ensemble design.

## Parallel implementation phases

### Phase 0 — Baseline and safeguards
- Keep changes on a feature branch.
- Run the existing backend tests before refactoring.
- Add architecture and model-license documentation.
- Keep existing API and web UI operational.

### Phase 1 — Provider registry
- Add typed provider/model configuration.
- Add health checks, timeouts, retries, and per-provider concurrency limits.
- Add mock-provider tests; no model download required.

### Phase 2 — Orchestrator
- Add capability routing and bounded parallel fan-out.
- Add candidate normalization and judge/consensus interface.
- Add deterministic single-model fallback.
- Test provider timeout, partial failure, all-provider failure, and prompt privacy.

### Phase 3 — Web workspace
- Add model/strategy selector based only on server catalog.
- Show which model(s) actually answered.
- Add streaming and cancellation after backend support is tested.
- Keep secrets server-side; do not store provider keys in browser storage.

### Phase 4 — Model operations
- Add model manifest validation, local model inventory, checksums, license records, and benchmark harness.
- Add download/resume support as a separate tested feature.
- Keep model weights out of Git history.

### Phase 5 — NOVA checkpoint research
- Select one base model after device/cloud benchmarking.
- Build a curated bilingual/code dataset with provenance.
- Fine-tune or distill on suitable compute; evaluate before publishing.
- Publish model card, license, hashes, and versioned artifacts.

### Phase 6 — Android + production cloud
- Add a native Android client after API stability.
- Add cloud deployment, PostgreSQL migration, monitoring, backups, rate limits, and security review.

## Acceptance criteria

- Existing API tests continue to pass.
- No provider secret appears in API responses, logs, or browser storage.
- Single-model mode works if all other providers are offline.
- Ensemble mode reports actual candidate model IDs and partial failures.
- Fan-out respects concurrency and timeout limits.
- Local-only mode makes no outbound model-provider calls.
- No model or dataset is redistributed without license/provenance review.
- Android memory constraints are respected; cloud parallelism is not misrepresented as on-device capability.
