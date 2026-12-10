#!/bin/sh
# Model N 0.2 ALL-FEATURES preview. Does not change scripts/official_chat.sh.
# Uses OpenWebText 0.2 generator (ncm-iwsp-gpt1-finetune) ONLY via NCM_FINETUNE.
# Passes --allow-finetune-dialogue-preview so --dialogue accepts that format.
# Do not point NCM_FINETUNE at frozen 0.1 ssunroll2 on this preview path.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
: "${NCM_FINETUNE:?set NCM_FINETUNE to Model N 0.2 OpenWebText generator latest.pt}"
: "${NCM_INFINI_CHECKPOINT:?set NCM_INFINI_CHECKPOINT to the Model N 0.2 Infini latest.pt}"
: "${NCM_MEMORY_DIR:?set NCM_MEMORY_DIR to a non-official preview memory directory}"
: "${NCM_SKILLS_DIR:=$here/../skills}"
case "$NCM_FINETUNE" in
  *ssunroll2*)
    echo "n02 preview refuses ssunroll2 (Model N 0.1 dialogue). Set NCM_FINETUNE to model-n-0.2." >&2
    exit 2
    ;;
esac
exec "$here/official_chat.sh" \
  --allow-finetune-dialogue-preview \
  --thinking \
  --tools \
  --skills \
  --skills-dir "$NCM_SKILLS_DIR" \
  --rsi \
  --memory \
  --memory-dir "$NCM_MEMORY_DIR" \
  --infini-attention \
  --infini-checkpoint "$NCM_INFINI_CHECKPOINT" \
  --infini-segment-len "${NCM_INFINI_SEGMENT_LEN:-512}" \
  "$@"
