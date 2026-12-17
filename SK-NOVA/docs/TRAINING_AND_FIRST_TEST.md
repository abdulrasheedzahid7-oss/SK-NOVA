# SK-NOVA: training and first test

## What this training produces

The training script performs supervised fine-tuning (SFT) with a 4-bit base model and LoRA adapters. It does **not** train a foundation model from random weights. This is the practical first model-customization step for a small project.

## Requirements

- A trusted Linux x86_64 cloud machine or self-hosted GitHub Actions runner with a supported NVIDIA CUDA GPU.
- Python 3.11 and enough GPU VRAM for the selected base model and sequence length.
- A Hugging Face account/token only if the selected model is gated or you want to publish the adapter. Store the token as the repository Actions secret `HF_TOKEN`; never commit it.
- Confirm the base model's license and acceptable use terms before training or deployment.

The Android phone is only a controller. Do not download model weights or run training/inference on the phone.

## Dataset

Copy `training/data/train.example.jsonl` to `training/data/train.jsonl`. Add high-quality examples as JSON Lines, each with a non-empty `text` field. Do not put private user data, secrets, credentials, copyrighted books, or personal conversations in the dataset. Keep a separate validation set before increasing training volume; this initial script is a smoke-test pipeline, not a quality benchmark.

## Run

1. Configure a trusted GPU runner with labels `self-hosted, linux, x64, gpu`.
2. Add `HF_TOKEN` in repository Settings → Secrets and variables → Actions only if needed.
3. Open Actions → SK-NOVA LoRA training → Run workflow.
4. Choose a model whose license you checked. Start with the default small instruct model and one epoch.
5. Inspect the run logs and download the `sk-nova-lora-adapter` artifact. Training is complete only if the workflow succeeds and the artifact exists.

The workflow intentionally does not run on standard GitHub-hosted runners because they are not guaranteed to have a GPU. GitHub stores code and orchestrates the job; the runner supplies compute.

## First model test

After deploying the adapter to an OpenAI-compatible inference server (or merging it into a compatible base model), configure that server as NOVA's primary model endpoint. Then test:

```bash
curl -sS http://YOUR_NOVA_HOST:8000/health
curl -sS http://YOUR_NOVA_HOST:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Explain a Python variable in two sentences."}],"strategy":"single"}'
```

A successful HTTP response with a non-empty `choices[0].message.content` confirms inference connectivity. It does not by itself prove the adapter improved model quality.

## Evaluation before calling it trained well

Keep a held-out validation set that was not used in training. Compare the base model and adapter on identical prompts for factual accuracy, instruction following, Urdu/English quality, hallucinations, and latency. Record scores and examples. Do not describe the model as improved unless the evaluation supports that claim.
