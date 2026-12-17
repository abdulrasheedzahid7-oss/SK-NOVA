# SK-NOVA Offline-First Development Plan

## Milestone 0.3.0 — Local inference path

- Keep the existing FastAPI API and browser chat UI.
- Configure the model adapter to call only a local inference server.
- Add a Termux launcher for `llama-server`.
- Keep model weights out of Git.
- Preserve browser-local conversation history.

## Acceptance checks

1. Backend tests pass.
2. Python modules compile.
3. Frontend JavaScript passes syntax checking.
4. With the local model server stopped, chat returns a clear unavailable error.
5. With a compatible local model server running, chat uses the local endpoint.
6. No cloud provider credentials are required.

## Next milestones

- Model catalog and hardware-aware model recommendations.
- Model download/import manager with license metadata and checksums.
- Model runtime health and loaded-model status.
- IndexedDB migration and export/import for browser history.
- Local account/profile UX, clearly distinguished from secure cloud accounts.
- Optional desktop/mobile packaging.

## Deployment boundary

GitHub is the source-code and release repository. It is not an inference host.
A public GitHub Pages site can host static assets but cannot execute a private
local GGUF model. Public API hosting is a separate future phase.
