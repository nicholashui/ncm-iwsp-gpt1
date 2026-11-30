#!/bin/sh
# Model N 0.2 decode-side planner with Infini-attention.
# scripts/official_chat.sh stays the Model N 0.1 path and does not pass this flag.
# Point NCM_PLANNER_DIR at a Model N 0.2 checkpoint directory, not at a file
# you still need as the untouched TinyLlama 1.1B Chat weights.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
exec "$here/official_chat.sh" --infini-attention "$@"
