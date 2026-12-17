#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

MODEL_PATH="${MODEL_PATH:-$HOME/models/model.gguf}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8080}"
THREADS="${THREADS:-2}"
CONTEXT="${CONTEXT:-2048}"

if ! command -v llama-server >/dev/null 2>&1; then
  echo "ERROR: llama-server was not found in PATH."
  echo "Install/build llama.cpp first: https://github.com/ggml-org/llama.cpp"
  exit 1
fi

if [ ! -f "$MODEL_PATH" ]; then
  echo "ERROR: Model file not found: $MODEL_PATH"
  echo "Set MODEL_PATH to the path of your licensed GGUF model."
  exit 1
fi

echo "Starting local SK-NOVA model runtime..."
echo "Model: $MODEL_PATH"
echo "Address: http://${HOST}:${PORT}/v1"
echo "This server is bound to localhost by default."
exec llama-server \
  --model "$MODEL_PATH" \
  --host "$HOST" \
  --port "$PORT" \
  --threads "$THREADS" \
  --ctx-size "$CONTEXT"
