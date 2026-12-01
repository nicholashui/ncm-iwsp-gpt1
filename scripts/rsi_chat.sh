#!/bin/sh
# Optional Model N 0.2 harness preview. Adds --rsi on top of the official wrapper.
# scripts/official_chat.sh stays temperature 0 with this flag, thinking, and tools off.
# Inference loads a frozen harness and runs one pass. It does not train.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
exec "$here/official_chat.sh" --rsi "$@"
