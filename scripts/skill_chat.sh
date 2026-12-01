#!/bin/sh
# Optional Model N 0.2 skills preview. Adds --skills on top of the official wrapper.
# scripts/official_chat.sh stays temperature 0 with thinking, tools, and skills off.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
exec "$here/official_chat.sh" --skills "$@"
