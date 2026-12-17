# SK NOVA — Development Roadmap

## Product direction

SK NOVA is a hybrid AI assistant: SK NOVA owns the product experience, API orchestration, user data model, and retrieval pipeline; external or self-hosted model providers supply language-model inference. The application should remain provider-agnostic.

## Stage 1 — Chat workspace (current developer preview)

- [x] Premium responsive chat layout and mobile navigation.
- [x] Browser-local chat history, search, deletion, and copy response.
- [x] Backend health indicator and optional tab-scoped API key input.
- [x] Connect to the existing non-streaming chat completion endpoint.
- [x] Preserve the existing backend and knowledge collector.
- [ ] Accessibility audit and browser/device QA.

## Stage 2 — Accounts and synchronized conversations

- [ ] Registration/login/logout UI with clear session expiry handling.
- [ ] Secure same-origin session cookie (HttpOnly, Secure in production, SameSite) rather than exposing session tokens to JavaScript.
- [ ] Browser chat uses the authenticated server-side conversation APIs.
- [ ] Rename, delete, and search conversations on the server.
- [ ] Ownership-isolation tests for every conversation and document endpoint.
- [ ] CSRF protection for cookie-authenticated mutations.

**Acceptance:** Two users cannot read or mutate each other's chats; browser refresh and another signed-in device restore server-synced conversations.

## Stage 3 — Streaming and model orchestration

- [ ] SSE streaming with incremental token rendering.
- [ ] Stop-generation/cancellation and clear error states.
- [ ] Provider registry with provider-specific settings kept server-side.
- [ ] Model capability metadata and configurable per-user model selection.
- [ ] Timeouts, retry policy, request IDs, and token/cost accounting.

**Acceptance:** A streamed response renders incrementally, can be cancelled, and provider errors do not leak credentials.

## Stage 4 — Knowledge engine

- [ ] Embedding interface with pluggable local/hosted providers.
- [ ] Vector index and hybrid lexical + semantic retrieval.
- [ ] Language-aware chunking and retrieval evaluation set.
- [ ] Source citations in answers and source metadata in the UI.
- [ ] User-controlled knowledge uploads, deletion, and re-indexing.
- [ ] License/provenance metadata and source allowlist.

**Acceptance:** Evaluation queries return relevant, traceable sources; deleting a source removes its chunks and vectors.

## Stage 5 — Multimodal and tools

- [ ] PDF/TXT ingestion with file size/type limits and malware scanning strategy.
- [ ] Image understanding via compatible vision providers.
- [ ] Voice input/output with explicit user controls.
- [ ] Tool calling with allowlisted tools, strict schemas, and approval gates for consequential actions.

**Acceptance:** Uploaded content is isolated per user; tool calls are validated and sensitive actions require approval.

## Stage 6 — Production readiness

- [ ] PostgreSQL migrations and automated backups.
- [ ] Rate limits, quotas, abuse controls, and audit events.
- [ ] Email verification, password reset, MFA, and session revocation.
- [ ] Secrets management, HTTPS, restrictive CORS, security headers.
- [ ] Observability, CI security checks, dependency scanning, load testing.
- [ ] Deployment guide and rollback procedure.

**Acceptance:** Documented restore/rollback, security review, monitored deployment, and repeatable CI pipeline.

## Non-goals for the current preview

- It is not a newly trained foundation model.
- It does not contain the whole internet or a bundled large corpus.
- It is not production-hardened authentication or a multi-tenant hosted service yet.
