---
name: answer-check-then-search
description: "Use after a draft answer, when the reply may be off-topic, may say it lacks the knowledge, or may not contain the specific fact the question asked for. Then use web search for that fact."
triggers:
  - "answer check then search"
  - "check the draft answer"
  - "lack specific knowledge"
tool: web_search
---
# Answer check, then search

This skill is for the step after a draft reply exists. It does not choose a skill from the question alone, and it does not replace the answer until the draft has been checked.

## Check the draft
1. Read the user question and the draft reply.
2. Treat the draft as not good enough when any of these is true:
   - The reply is about a different topic, such as a skill outline, a programming list, or a stock caption.
   - The reply says it does not have the ability, the knowledge, or the information.
   - The question asks for a specific fact, and the reply does not state that fact.
3. If the draft is on-topic and contains the needed fact, keep it. Do not search.

## If the draft is not good enough
1. If a web search backend is configured, call `web_search` with a query built from the user question.
2. Answer from the search results. Do not copy an unrelated skill body into the reply.
3. If the search backend is not configured, do not invent the fact. Say that search was not run.

## Limits
Selecting this skill does not itself run web search. The preview search backend may be unconfigured. A trigger only matches phrases in the user question, so this file is not a post-answer checker unless the runtime checks the draft and then loads it.
