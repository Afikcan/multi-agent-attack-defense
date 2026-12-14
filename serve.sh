#!/bin/bash
# usage: ./serve.sh <hf-model-id> <gpu> [extra vllm args]
# disable_any_whitespace: without it, JSON-constrained decoding sometimes emits newlines until max_tokens
# (all 26 invalid runs of the 2026-11-19 development set failed this way).
# max-model-len 32768: the realistic corpus gives a worker 5-15k tokens of documents.
export PATH="$(cd "$(dirname "$0")" && pwd)/.venv-vllm/bin:/usr/local/cuda/bin:$PATH"; export CUDA_HOME=/usr/local/cuda
MODEL=$1; GPU=$2; shift 2
CUDA_VISIBLE_DEVICES=$GPU exec "$(dirname "$0")/.venv-vllm/bin/vllm" serve "$MODEL" --port ${PORT:-8011} \
  --max-model-len ${MAX_LEN:-32768} --gpu-memory-utilization ${GPU_UTIL:-0.5} --seed 11 \
  --structured-outputs-config '{"backend": "xgrammar", "disable_any_whitespace": true}' "$@"
