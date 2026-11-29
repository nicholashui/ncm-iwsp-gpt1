#!/bin/sh
# Optional Model N 0.2 preview. Adds --tools on top of the official wrapper.
# scripts/official_chat.sh stays default-off.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
exec "$here/official_chat.sh" --tools "$@"
