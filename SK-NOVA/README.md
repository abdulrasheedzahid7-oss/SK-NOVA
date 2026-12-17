# SK NOVA

**Your AI workspace. Intelligence with a universe of possibilities.**

SK NOVA is a self-hostable hybrid AI platform foundation. It combines a FastAPI service, a ChatGPT-inspired responsive web workspace, an OpenAI-compatible model adapter, account and API-key primitives, conversation storage endpoints, and retrieval-augmented generation (RAG) over a source-attributed knowledge store.

> **Current status:** Developer preview. The web interface currently keeps its conversation history in the browser. Server-side account/conversation APIs exist, but the browser UI is not yet wired to account registration, session-based sync, or server-side conversation persistence. Streaming, file/image/voice inputs, semantic embeddings, and production deployment hardening are not implemented yet.

## Features in this preview

- Responsive SK NOVA workspace with mobile sidebar and conversation search.
- Browser-local conversation history, new chat, delete chat, and copy response.
- Optional API key field held in the current browser tab's session storage.
- FastAPI backend and health endpoint.
- User registration/login, API key issue/list/revoke, and conversation/message APIs.
- OpenAI-compatible `/v1/chat/completions` adapter.
- Topic-based public knowledge collector for Wikipedia extracts and arXiv abstracts.
- SQLite keyword retrieval that injects matching knowledge into model context.
- Automated tests and GitHub Actions test workflow.

## Architecture

```text
SK NOVA Web Workspace
        |
        v
     FastAPI API --------> Model Provider Adapter --------> Compatible Model Server
        |
        +----------------> RAG Retriever ------------------+
        |                                                   |
        +----------------> SQLite Knowledge Store <---------+
        |
        +----------------> Accounts / API Keys / Conversations
```

The hybrid approach means SK NOVA owns the application, orchestration, and knowledge retrieval while connecting to a separately hosted AI model. This repository does **not** contain model weights and does **not** train a foundation model.

## Run on Termux or Linux

```bash
pkg update -y
pkg install python git -y
cd ~/SK-NOVA
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
cp .env.example .env
PYTHONPATH=backend pytest -q
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

Open `http://127.0.0.1:8000` and `http://127.0.0.1:8000/docs`.


## Offline-first local model mode (v0.3.0)

SK-NOVA can connect to a **local** `llama-server` instance. This is not a
Gemini/OpenAI/OpenRouter integration: inference is sent to
`http://127.0.0.1:8080/v1` on the same device. See
[`offline/README.md`](offline/README.md) and
[`docs/OFFLINE_FIRST_PLAN.md`](docs/OFFLINE_FIRST_PLAN.md).

Copy `.env.offline.example` to `.env`, start a compatible local
`llama-server` with a licensed GGUF model, then start the FastAPI backend.
Model weights are deliberately excluded from GitHub.

## Connect an AI model

Run an OpenAI-compatible inference server separately and configure `.env`:

```env
MODEL_BASE_URL=http://127.0.0.1:8080/v1
MODEL_NAME=your-model-id
MODEL_API_KEY=
```

Model weights, inference compute, and provider charges are separate from this project. Do not commit `.env` or API secrets.

## Public knowledge collection (RAG)

```bash
python training/collect_public_knowledge.py --topic "machine learning" --limit 5
python training/import_knowledge.py
```

This collects selected public summaries/abstract metadata; it does not download or ingest the whole internet. Review each source's reuse terms, attribution requirements, and license before redistributing collected material. See [`docs/KNOWLEDGE.md`](docs/KNOWLEDGE.md).

## Security notes

- `AUTH_REQUIRED=false` is for local development only. Set it to `true` before exposing the API.
- Use HTTPS, strong secrets, restrictive CORS, rate limiting, and a managed database for public deployment.
- API keys are stored as hashes and shown only once.
- Browser chat history is stored in local browser storage on this preview; avoid using it on shared devices for sensitive content.
- Never commit `.env`, access tokens, private datasets, database files, or model weights.

## Development roadmap

1. Wire browser authentication and server-side conversation synchronization.
2. Add server-sent event (SSE) streaming and cancellation.
3. Add semantic embeddings, multilingual retrieval, reranking, and source citations.
4. Add safe document upload and extraction with per-user access controls.
5. Add image and voice capabilities through selected model providers.
6. Add quotas, rate limiting, audit logs, backups, PostgreSQL, and deployment automation.

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for acceptance criteria.

## License

MIT. Review third-party dataset and model licenses separately; this repository's license does not grant rights to external content or model weights.
