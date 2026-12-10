@echo off
REM Model N 0.2 ALL-FEATURES preview on NicNicNic.
REM Does NOT modify official_chat.sh / splice10 / Model N 0.1.
REM Uses OpenWebText 0.2 generator (ncm-iwsp-gpt1-finetune, step 108000) ONLY.
REM Preview flag --allow-finetune-dialogue-preview lets --dialogue load that format.
REM Do NOT point NCM_FINETUNE at frozen 0.1 ssunroll2 on this preview path.
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1
set PYTHONPATH=E:\Project\ncm-iwsp-gpt1
set NCM_TOKENIZER=E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt
set NCM_FINETUNE=E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt
set NCM_PREFIX_HEAD=E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt
set NCM_PLANNER_DIR=E:\Project\ncm-iwsp-gpt1-iwsp-l2lmsplice7\tinyllama-11b-chat
set NCM_CONFIG=E:\Project\ncm-iwsp-gpt1\configs\target_phase3.yaml
set NCM_INFINI_CHECKPOINT=E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt
set NCM_MEMORY_DIR=E:\Project\ncm-iwsp-gpt1-model-n-0.2-preview-memory
set NCM_SKILLS_DIR=E:\Project\ncm-iwsp-gpt1\skills
REM t420: live no-key web search (Bing RSS + Wikipedia API) for this preview only.
set NCM_LIVE_SEARCH=1
if not exist "%NCM_MEMORY_DIR%" mkdir "%NCM_MEMORY_DIR%"
cd /d E:\Project\ncm-iwsp-gpt1
E:\Project\ncm-iwsp-gpt1\.venv\Scripts\python.exe -u -m ncm_iwsp_gpt1.chat_lmsplice --config "%NCM_CONFIG%" --tokenizer "%NCM_TOKENIZER%" --finetune "%NCM_FINETUNE%" --prefix-head "%NCM_PREFIX_HEAD%" --planner-dir "%NCM_PLANNER_DIR%" --dialogue --allow-finetune-dialogue-preview --temperature 0 --top-k 0 --top-p 1 --seed 0 --device cuda --planner-device cuda --thinking --tools --skills --skills-dir "%NCM_SKILLS_DIR%" --rsi --memory --memory-dir "%NCM_MEMORY_DIR%" --infini-attention --infini-checkpoint "%NCM_INFINI_CHECKPOINT%" --infini-segment-len 512 %*
