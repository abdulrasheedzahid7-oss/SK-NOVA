# SK-NOVA Offline Runtime

This directory documents and configures the **local-only inference path**.
SK-NOVA does not call Gemini, OpenAI, or OpenRouter in this mode.

## How it works

Browser UI -> SK-NOVA FastAPI -> local `llama-server` -> local GGUF model

The model file stays on the device or on a storage location you control. The
GitHub repository stores source code and configuration, not model weights.

## Requirements

- A compatible `llama.cpp` build that provides `llama-server`.
- A GGUF model whose license permits your intended use.
- Enough RAM and free storage for the selected model and its context.
- Start with a small quantized model; mobile hardware may be slow or unable to
  load larger models.

## Start

1. Build/install `llama.cpp` for your device using its official instructions:
   https://github.com/ggml-org/llama.cpp
2. Put your chosen GGUF file in a private local folder, for example
   `~/models/model.gguf`. Do not commit the model file to this repository.
3. Start the local model server:

   ```bash
   MODEL_PATH="$HOME/models/model.gguf" \
   HOST="127.0.0.1" PORT="8080" \
   bash offline/termux/start-llama-server.sh
   ```

4. In another Termux session, start SK-NOVA:

   ```bash
   cd ~/SK-NOVA
   cp .env.offline.example .env
   python -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements-dev.txt
   PYTHONPATH=backend pytest -q
   uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
   ```

5. Open `http://127.0.0.1:8000`.

## Important

- `127.0.0.1:8080` is a local inference server, not a cloud AI provider.
- First-time setup and model download require internet. Once all required files
  are present locally, inference can run without internet.
- Browser history is currently stored in browser localStorage, not synced to
  other devices.
- A static GitHub Pages deployment cannot run a private GGUF model by itself.
  The local runtime must run on the user's device, or a separately hosted
  inference server must be provided.
