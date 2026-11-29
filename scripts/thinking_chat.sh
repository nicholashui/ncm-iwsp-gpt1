#!/bin/sh
# Optional Model N 0.2 thinking preview. Adds --thinking on top of the official wrapper.
# scripts/official_chat.sh stays temperature 0 with thinking and tools off.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
exec "$here/official_chat.sh" --thinking "$@"
