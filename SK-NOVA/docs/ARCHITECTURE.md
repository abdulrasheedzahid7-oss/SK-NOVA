# SK NOVA Architecture

- `backend/app/main.py`: FastAPI routes and application assembly.
- `backend/app/auth.py`: session and API-key authentication dependencies.
- `backend/app/db.py`: local SQLite schema and persistence.
- `backend/app/brain/`: provider adapter, system prompt, and RAG retrieval.
- `web/`: responsive SK NOVA browser workspace.
- `training/`: public knowledge collector and JSONL preparation/import utilities.
- `docs/ROADMAP.md`: planned stages and acceptance criteria.

The language model is external and is not bundled. Current retrieval is SQLite keyword search; streaming, semantic embeddings, PostgreSQL, multimodal inputs, and production hardening remain future work.
