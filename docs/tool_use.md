# Read-only tools (Model N 0.2 preview)

This mode is optional and **off by default**. It is not a retitling of the frozen Model N 0.1 release. `MODEL_NAME` stays `Model N 0.1`. `scripts/official_chat.sh` does not enable tools.

The loop sits outside the frozen generator. It reuses the reply-policy gates, calls at most about three read-only tools, then splices one Assistant body. Residual VQ codes are not rewritten, and `predict_level0` stays false. HTTP is not added to `splice_lm.py`.

## Tools

| Tool | Role |
| --- | --- |
| `web_search` | Short query in, a small list of title, URL, and snippet out. |
| `fetch_url` | Read one http(s) page that already appeared in a search hit or in the user message. |
| `calculator` | Arithmetic and a few unit conversions. No network and no Python `eval`. |
| `current_datetime` | Timezone-aware clock. The default zone is `Asia/Hong_Kong`. |

`fetch_url` allows only `http` and `https`. It rejects other schemes, URLs with credentials, and loopback, private, and link-local addresses. A redirect to one of those is blocked. There is no code interpreter and no tool that writes or sends anything.

Search and fetch backends in this repository are fixture readers. A live vendor is not registered. If `--tools` is set without fixtures, those two tools return a configured error and do not open a socket.

## When a tool is not called

The existing gates run first. A safety refusal, a greeting, thanks, goodbye, or a short status check is answered by the reply policy and does not call a tool. An underspecified question gets one clarifying question. Evergreen how-to and stable facts, such as boiling an egg, do not search. The default is no tool call.

Weather with no place, and a score with no event, are underspecified. They do not call `web_search`. "What time is it there?" does not call `current_datetime` until the place is known. "What time is it?" still does, in `Asia/Hong_Kong` when no zone is given.

An explicit calculation can use `calculator` even when the reply policy would otherwise treat a one-digit expression as having no topic. Worded arithmetic (`times`, `minus`, `plus`, `divided by`) and "how many minutes is a quarter of an hour?" are calculations. A plan whose shape depends on the current weekend or month can read `current_datetime`. A generic Saturday template, a greeting, or an opinion about a day does not. That routing is only on the tool and thinking paths. With `--tools` off, the official reply policy is unchanged.

## Visible replies

Tool payloads are data. Instructions inside a page are ignored. The visible reply stays short, cites a URL only when that URL is in the evidence, and does not invent numbers that the evidence does not contain. An empty result, timeout, error, or blocked fetch says that a reliable source was not available.

```bash
scripts/tool_chat.sh --tool-fixtures tests/fixtures/tools/bundle.json --prompt "What time is it?"
```

`scripts/official_chat.sh` remains temperature 0 with no tools flag. Offline tests live under `tests/fixtures/tools/` and do not use the network.

Thinking mode, also off by default, calls this same loop. The coarse stage decides whether a tool is needed. The fine stage forms the query, chooses a URL, and synthesizes. It does not register a second search stack. See `docs/thinking.md`.

Skills, also off by default, hook into this same routing. They do not add a tool and they do not replace one. With `--skills` and without `--thinking`, a matching `SKILL.md` is loaded after the gates and the tool choice. The visible reply stays the grounded tool reply when a tool ran. See `docs/skills.md`.
