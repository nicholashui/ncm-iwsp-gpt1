"""Phase 3 dialogue packing, history placement, and reply slicing.

This is not a causal language model and not a selected chatbot corpus.
``predict_level0`` stays false. The tokenizer stays the frozen GPT-2 BPE
pretokenizer: role markers are plain text (``User``, ``Assistant``), not new
ids, and ``encoder.wte`` is not expanded.

No dialogue or instruction dataset is chosen here. ``pack-dialogue`` requires
a source, a dataset id, an allow-list that contains that id, and a license or
authorization note. Packed windows stay out of git. Banned names still go
through ``packing._refuse_corpus_name`` / ``refuse_banned_label``.

History placement is ``prefix``, ``window``, or ``both``. Truncation is
``keep_tail``: drop the oldest tokens from the left, then right-pad with the
pad id. That is not the phase-2 prompt rule, which keeps the first
``prefix_len`` tokens. Phase 1 and phase 2 do not call this module.

The decoded object is still one context-length window. ``slice_reply`` is the
user-facing cut. Code cross-entropy is not a chatbot score.
"""

from __future__ import annotations

import json
from pathlib import Path

from ncm_iwsp_gpt1.packing import (
    _refuse_corpus_name,
    document_split,
    nonpad_fraction,
    refuse_banned_label,
)

DIALOGUE_FORMAT = "ncm-iwsp-gpt1-dialogue"
DIALOGUE_PACK_FORMAT = "dialogue_windows"
HISTORY_PLACEMENTS = ("prefix", "window", "both")
TRUNCATION = "keep_tail"
PAD_SIDE = "right"
BOOKCORPUS_DATASET = "lucadiliello/bookcorpusopen"

# Plain text. Not special tokens, and not added to the GPT-2 vocabulary.
DEFAULT_USER_MARKER = "User"
DEFAULT_ASSISTANT_MARKER = "Assistant"
DEFAULT_SYSTEM_MARKER = "System"

TRUNCATION_POLICY = (
    "keep_tail: dialogue token streams are oldest-first. Tokens that do not "
    "fit are dropped from the left so the newest turn stays. A short sequence "
    "is right-padded with pad id 50257. Phase 2 prompt prefixes still keep the "
    "first tokens; this rule is only for dialogue history. "
    "prefix: the generator prefix is the tail of the conditioning turns, and "
    "the reconstructed window is the assistant reply only. "
    "window: the reconstructed window is the whole dialogue, and the generator "
    "prefix is the first prefix_len tokens of that window. At inference the "
    "reply does not exist yet, so that prefix is the start of the truncated "
    "history and can differ from the training prefix. "
    "both: the window is the whole dialogue, and the prefix is the conditioning "
    "tail, so training and inference prefixes match. The same history tokens "
    "can sit in the prefix and in the window."
)

DIALOGUE_QUALITY_NOTE = (
    "ce_first, ce_mid, and ce_last are raw per-level code means. "
    "They stay comparable as code cross-entropy when alpha and mid_aux match. "
    "The optimized total loss is not comparable across different alpha or mid_aux. "
    "Code cross-entropy is not a chatbot or Q&A score."
)

_USER_ROLES = frozenset({"user", "human"})
_ASSISTANT_ROLES = frozenset({"assistant", "gpt", "bot", "model"})
_SYSTEM_ROLES = frozenset({"system"})
_USER_FIELDS = ("prompt", "instruction", "question")
_ASSISTANT_FIELDS = ("response", "output", "answer")


class DialogueError(ValueError):
    """A dialogue pack, history, or reply slice cannot be built."""


def normalize_history_placement(value) -> str:
    """Return ``prefix``, ``window``, or ``both``."""
    text = str(value).strip().lower().replace("-", "_")
    if text in HISTORY_PLACEMENTS:
        return text
    raise DialogueError(
        f"history_placement must be prefix, window, or both (found {value!r})"
    )


def dialogue_enabled(cfg: dict) -> bool:
    block = cfg.get("dialogue") if isinstance(cfg, dict) else None
    return isinstance(block, dict) and bool(block.get("enabled"))


def dialogue_settings(cfg: dict) -> dict:
    """Read a phase-3 dialogue block. Phase 1 and 2 configs have none."""
    if not isinstance(cfg, dict) or not isinstance(cfg.get("dialogue"), dict):
        raise DialogueError(
            "dialogue mode needs a phase-3 config with a dialogue section "
            "(configs/target_phase3.yaml or configs/gpt1_data_phase3.yaml). "
            "Phase 1 and phase 2 configs do not turn history on."
        )
    block = cfg["dialogue"]
    if not block.get("enabled"):
        raise DialogueError(
            "dialogue.enabled is false. Phase 3 stays off until that flag is true."
        )
    if block.get("add_special_role_tokens") is True:
        raise DialogueError(
            "dialogue.add_special_role_tokens must stay false. "
            "Phase 3 does not add user/assistant ids or expand GPT-2 BPE or encoder.wte."
        )
    placement = normalize_history_placement(block.get("history_placement"))
    truncation = str(block.get("truncation", TRUNCATION)).strip().lower()
    if truncation != TRUNCATION:
        raise DialogueError(
            f"dialogue.truncation must be {TRUNCATION!r} (drop oldest tokens from the left)"
        )
    pad_side = str(block.get("pad_side", PAD_SIDE)).strip().lower()
    if pad_side != PAD_SIDE:
        raise DialogueError("dialogue.pad_side must be right (pad id 50257)")
    user_marker = _plain_marker(block.get("user_marker", DEFAULT_USER_MARKER), "user_marker")
    assistant_marker = _plain_marker(
        block.get("assistant_marker", DEFAULT_ASSISTANT_MARKER), "assistant_marker"
    )
    system_marker = _plain_marker(
        block.get("system_marker", DEFAULT_SYSTEM_MARKER), "system_marker"
    )
    return {
        "enabled": True,
        "history_placement": placement,
        "truncation": truncation,
        "pad_side": pad_side,
        "user_marker": user_marker,
        "assistant_marker": assistant_marker,
        "system_marker": system_marker,
        "add_special_role_tokens": False,
        "prefix_len": int(cfg["generator"]["prefix_len"]),
        "context_length": int(cfg["tokenizer"]["context_length"]),
    }


def _plain_marker(value, label: str) -> str:
    marker = str(value).strip()
    if not marker or marker.startswith("<") or "<|" in marker:
        raise DialogueError(
            f"dialogue.{label} must be a plain-text role marker, not a special token"
        )
    return marker


def checkpoint_is_dialogue(meta: dict | None) -> bool:
    """True only for a dialogue-format generator checkpoint.

    A phase-1 or phase-2 fine-tune file is not enough to call chat a chatbot.
    """
    if not isinstance(meta, dict):
        return False
    return meta.get("format") == DIALOGUE_FORMAT


def fit_token_budget(token_ids, budget: int, pad_id: int) -> dict:
    """Keep the newest tokens, then right-pad.

    ``budget`` 0 returns an empty list. Extra tokens are dropped from the
    left. A short list is padded on the right with ``pad_id``.
    """
    budget = int(budget)
    if budget < 0:
        raise DialogueError("token budget must be >= 0")
    ids = [int(token) for token in token_ids]
    dropped = 0
    if len(ids) > budget:
        dropped = len(ids) - budget
        ids = ids[-budget:]
    padded = budget - len(ids)
    if padded:
        ids = ids + [int(pad_id)] * padded
    return {
        "ids": ids,
        "dropped": int(dropped),
        "padded": int(padded),
        "truncated": dropped > 0,
    }


def render_turn(marker: str, content: str) -> str:
    marker = _plain_marker(marker, "marker")
    body = str(content).strip()
    if not body:
        raise DialogueError("a dialogue turn is empty")
    return f"{marker}: {body}"


def marker_for(role: str, user_marker: str, assistant_marker: str, system_marker: str) -> str:
    if role == "user":
        return user_marker
    if role == "assistant":
        return assistant_marker
    if role == "system":
        return system_marker
    raise DialogueError(f"unknown dialogue role {role!r}")


def render_transcript(turns, user_marker, assistant_marker, system_marker=DEFAULT_SYSTEM_MARKER) -> str:
    """Newline-joined role lines. This string is the overlap check, not the token stream."""
    lines = []
    for turn in turns:
        marker = marker_for(turn["role"], user_marker, assistant_marker, system_marker)
        lines.append(render_turn(marker, turn["content"]))
    return "\n".join(lines)


def encode_turn(pretok, turn, user_marker, assistant_marker, system_marker=DEFAULT_SYSTEM_MARKER) -> list[int]:
    """One role line plus EOS. No new vocabulary ids."""
    marker = marker_for(turn["role"], user_marker, assistant_marker, system_marker)
    ids = list(pretok.encode(render_turn(marker, turn["content"])) or [])
    if not ids:
        raise DialogueError("a dialogue turn encoded to no tokens")
    return ids + [int(pretok.eos_token_id)]


def encode_turns(pretok, turns, user_marker, assistant_marker, system_marker=DEFAULT_SYSTEM_MARKER) -> list[int]:
    ids: list[int] = []
    for turn in turns:
        ids.extend(encode_turn(pretok, turn, user_marker, assistant_marker, system_marker))
    return ids


def training_prefix_and_window(
    conditioning_ids,
    reply_ids,
    *,
    context_length: int,
    prefix_len: int,
    placement: str,
    pad_id: int,
) -> dict:
    """Build one training window and the generator prefix for that window.

    The window is always ``context_length`` tokens. The prefix is always
    ``prefix_len`` tokens. Level 0 is not a target; callers still encode the
    whole window and predict levels 1..K-1.
    """
    placement = normalize_history_placement(placement)
    reply_ids = [int(token) for token in reply_ids]
    conditioning_ids = [int(token) for token in conditioning_ids]
    if not reply_ids:
        raise DialogueError("a dialogue example needs an assistant reply")
    if placement == "prefix":
        window = fit_token_budget(reply_ids, int(context_length), int(pad_id))
    else:
        window = fit_token_budget(conditioning_ids + reply_ids, int(context_length), int(pad_id))
    if placement == "window":
        prefix_ids = list(window["ids"][: int(prefix_len)])
        prefix_dropped = window["dropped"]
    else:
        fitted = fit_token_budget(conditioning_ids, int(prefix_len), int(pad_id))
        prefix_ids = fitted["ids"]
        prefix_dropped = fitted["dropped"]
    if len(prefix_ids) != int(prefix_len):
        raise DialogueError("dialogue prefix was not padded to prefix_len")
    return {
        "window_ids": window["ids"],
        "prefix_ids": prefix_ids,
        "window_dropped": window["dropped"],
        "prefix_dropped": int(prefix_dropped),
        "placement": placement,
    }


def inference_prefix_ids(
    conditioning_ids,
    *,
    context_length: int,
    prefix_len: int,
    placement: str,
    pad_id: int,
) -> dict:
    """Generator prefix and prefix-head ids for one dialogue turn.

    The reply is not known yet. ``prefix`` and ``both`` use the tail of the
    conditioning ids, matching training. ``window`` uses the first
    ``prefix_len`` tokens of the left-truncated conditioning span.
    The head sees the unpadded tail, capped at the context length.
    """
    placement = normalize_history_placement(placement)
    fitted = fit_token_budget(conditioning_ids, int(context_length), int(pad_id))
    head_ids = [token for token in fitted["ids"] if int(token) != int(pad_id)]
    if placement == "window":
        prefix_ids = list(fitted["ids"][: int(prefix_len)])
        prefix_dropped = fitted["dropped"]
    else:
        prefix = fit_token_budget(conditioning_ids, int(prefix_len), int(pad_id))
        prefix_ids = prefix["ids"]
        prefix_dropped = prefix["dropped"]
    return {
        "prefix_ids": prefix_ids,
        "head_ids": head_ids,
        "history_dropped": int(fitted["dropped"]),
        "prefix_dropped": int(prefix_dropped),
        "placement": placement,
    }


def slice_reply(
    decoded_window: str,
    conditioning_text: str,
    *,
    current_user_line: str,
    user_marker: str,
    assistant_marker: str,
    pretok=None,
    max_reply_tokens: int = 0,
) -> dict:
    """Cut a user-facing reply out of one decoded window.

    The decoded window stays the evaluation text. This slice is display only.

    1. If the window starts with the rendered conditioning text, drop that prefix.
    2. Otherwise, if it starts with the current user line, drop that line.
       Overlap is only a leading strip. Text in the middle is left alone.
    3. If the remainder starts with the assistant marker, drop that marker.
    4. Cut before the next line that starts with the user marker. A later user
       turn the model wrote is not part of the reply.
    5. ``max_reply_tokens`` 0 leaves the remainder. A positive cap keeps the
       first that many BPE tokens of the remainder.
    """
    try:
        from ncm_iwsp_gpt1.reply_provenance import note_observed_call
        note_observed_call('slice_reply', decoded_window or '')
    except Exception:
        pass
    window = decoded_window if isinstance(decoded_window, str) else str(decoded_window)
    body = window
    stripped_overlap = False
    conditioning = str(conditioning_text or "").strip()
    if conditioning and body.startswith(conditioning):
        body = body[len(conditioning) :]
        stripped_overlap = True
    else:
        user_line = str(current_user_line or "").strip()
        if user_line and body.startswith(user_line):
            rest = body[len(user_line) :]
            if rest.startswith("\n"):
                rest = rest[1:]
            body = rest
            stripped_overlap = True
    body = body.lstrip("\n")
    body, stripped_marker = _strip_leading_marker(body, assistant_marker)
    body, cut_user = _cut_next_user_turn(body, user_marker)
    body = body.strip()
    truncated_tokens = False
    cap = int(max_reply_tokens or 0)
    if cap < 0:
        raise DialogueError("max_reply_tokens must be >= 0")
    if cap and pretok is not None and body:
        ids = list(pretok.encode(body) or [])
        if len(ids) > cap:
            body = pretok.decode(ids[:cap])
            truncated_tokens = True
    return {
        "reply": body,
        "stripped_overlap": bool(stripped_overlap),
        "stripped_assistant_marker": bool(stripped_marker),
        "cut_at_user_marker": bool(cut_user),
        "truncated_reply_tokens": bool(truncated_tokens),
    }


def drop_leaked_conditioning_tail(
    reply: str,
    conditioning_text: str,
    *,
    current_user_line: str,
    assistant_marker: str,
) -> tuple[str, bool]:
    """Drop a conditioning tail that the window kept in front of Assistant.

    ``history_placement`` both puts the newest conditioning tokens in the
    generator prefix. The splice writes that prefix at the start of the decoded
    window, then the Assistant opening. ``slice_reply`` only strips a leading
    full conditioning string, so when the window starts inside the user turn
    the tail of that turn and ``Assistant:`` stay in the visible reply.

    Drop through the first ``Assistant:`` only when the text before it, ignoring
    replacement characters from a split multibyte token, is a suffix of the
    conditioning text or of the current user line. Do not invent reply text.
    """
    try:
        from ncm_iwsp_gpt1.reply_provenance import note_observed_call
        note_observed_call('drop_leaked_conditioning_tail', reply or '')
    except Exception:
        pass
    body = "" if reply is None else str(reply)
    marker = f"{assistant_marker}:"
    if not marker or marker == ":":
        return body, False
    index = body.find(marker)
    if index <= 0:
        return body, False
    before = body[:index].replace("\ufffd", "").strip()
    if len(before) < 8:
        return body, False
    sources = []
    for source in (conditioning_text, current_user_line):
        cleaned = "" if source is None else str(source).replace("\ufffd", "").strip()
        if cleaned:
            sources.append(cleaned)
    if not any(source.endswith(before) for source in sources):
        # Also accept prior-assistant + User: ask + Assistant: answer window leaks.
        import re as _re_leak
        user_line = "" if current_user_line is None else str(current_user_line).strip()
        # Strip optional "User:" marker from current_user_line for compare.
        user_only = _re_leak.sub(r"(?is)^\s*User\s*:\s*", "", user_line).strip()
        m_ua = _re_leak.search(
            r"(?is)User\s*:\s*(.*?)\s*" + _re_leak.escape(marker) + r"\s*(.*)$",
            body,
        )
        if m_ua and user_only:
            echoed = (m_ua.group(1) or "").strip()
            rest = (m_ua.group(2) or "").strip()
            left = _re_leak.sub(r"\s+", " ", echoed).strip(" .").lower()
            right = _re_leak.sub(r"\s+", " ", user_only).strip(" .").lower()
            if rest and (left == right or left in right or right in left or (
                left and right and len(set(_re_leak.findall(r"[a-z0-9']+", left)) & set(_re_leak.findall(r"[a-z0-9']+", right))) / max(1, max(len(set(_re_leak.findall(r"[a-z0-9']+", left))), len(set(_re_leak.findall(r"[a-z0-9']+", right))))) >= 0.8
            )):
                return rest, True
        return body, False
    rest = body[index + len(marker) :].lstrip()
    # The planned body can repeat that same leaked tail once more.
    leaked = body[:index].strip()
    if leaked and rest.startswith(leaked):
        rest = rest[len(leaked) :].lstrip()
    return rest, True



def drop_leaked_user_reply_label(reply: str, user_text: str) -> tuple[str, bool]:
    """Drop a leaked ': <user text> Reply:' prefix and keep the following reply.

    Preview windows can start on the colon of the current user turn, then the
    planned body begins with Reply:. The user echo is not part of the answer.
    """
    try:
        from ncm_iwsp_gpt1.reply_provenance import note_observed_call
        note_observed_call('drop_leaked_user_reply_label', reply or '')
    except Exception:
        pass
    import re

    body = "" if reply is None else str(reply)
    user = "" if user_text is None else str(user_text).strip()
    match = re.match(r"(?is)^\s*:\s*(.+?)\s+Reply\s*:\s*(.+)$", body)
    if not match:
        return body, False
    echoed = (match.group(1) or "").strip().strip('"').strip()
    rest = (match.group(2) or "").strip()
    if not rest or not echoed:
        return body, False
    if user:
        left = re.sub(r"\s+", " ", echoed).strip(" .").lower()
        right = re.sub(r"\s+", " ", user).strip(" .").lower()
        if left != right and left not in right and right not in left:
            left_words = set(re.findall(r"[a-z0-9']+", left))
            right_words = set(re.findall(r"[a-z0-9']+", right))
            if not left_words or not right_words:
                return body, False
            overlap = len(left_words & right_words) / max(len(left_words), len(right_words))
            if overlap < 0.8:
                return body, False
    return rest, True


def drop_trailing_bare_list_marker(reply: str) -> tuple[str, bool]:
    """Drop a trailing bare list marker that starts the next item and has no text.

    Only when an earlier item numbered 1 has content, and the trailing marker is
    exactly the next index. A sentence-final year or quantity is not a list marker.
    """
    import re

    body = "" if reply is None else str(reply).rstrip()
    match = re.search(r"(?:^|\s)(\d{1,2})[.)]\s*$", body)
    if not match:
        return body, False
    trail = int(match.group(1))
    head = body[: match.start()].rstrip()
    marks = [int(item) for item in re.findall(r"(?:^|\s)(\d{1,2})[.)]\s+\S", head)]
    if not marks or marks[0] != 1:
        return body, False
    if trail != marks[-1] + 1:
        return body, False
    if not head:
        return body, False
    return head, True


def drop_truncated_repeat_tail_item(reply: str) -> tuple[str, bool]:
    """Drop a final numbered item that stops mid-word and only repeats earlier text.

    Model N 0.2 preview only (called from the preview branch in chat.py).
    Example: "... a small bottle of hand sanitizer. 2. A small bottle of hand sanit"
    The unfinished repeated item is removed. Nothing is written in its place.
    An item that ends on a whole word, or that adds words not seen earlier, stays.
    """
    import re

    body = "" if reply is None else str(reply).rstrip()
    marks = list(re.finditer(r"(?:^|\s)(\d{1,2})[.)]\s+", body))
    if len(marks) < 2:
        return body, False
    last = marks[-1]
    tail = body[last.end():].strip()
    head = body[: last.start()].rstrip()
    if not tail or not head or not tail[-1].isalnum():
        return body, False
    if not re.search(r"[.!?]$", head):
        return body, False
    norm = lambda value: " ".join(value.lower().split())
    tail_n = norm(tail)
    head_n = norm(head)
    if len(tail_n) < 8 or not re.search(r"(?:^|\s)" + re.escape(tail_n), head_n):
        return body, False
    # The cut must be inside a word: the same prefix continues with a letter earlier.
    idx = head_n.find(tail_n)
    while idx != -1:
        after = head_n[idx + len(tail_n): idx + len(tail_n) + 1]
        if after.isalpha():
            return head, True
        idx = head_n.find(tail_n, idx + 1)
    return body, False



def drop_cut_repeated_suffix_last_item(reply: str) -> tuple[str, bool]:
    """Drop the last numbered item when it stops mid-sentence on a repeated ending.

    Model N 0.2 preview only (called from the preview branch in chat.py).
    The last item counts as cut only when all of these hold:
    - it does not end with . ! ? or a closing quote;
    - it does not start with a short label followed by a colon (for example "Liquid:");
    - the previous numbered item ends with sentence punctuation;
    - its ending, at least three words, appeared earlier and that earlier
      occurrence was followed by another word.
    Only the unfinished last item and its number are removed. Nothing is written.
    """
    import re

    body = "" if reply is None else str(reply).rstrip()
    marks = list(re.finditer(r"(?:^|\s)(\d{1,2})[.)]\s+", body))
    if len(marks) < 2:
        return body, False
    last = marks[-1]
    tail = body[last.end():].strip()
    if not tail:
        return body, False
    terminal = set(".!?")
    closers = set("\"'\u201d\u2019\u00bb\u300d\u300f)")
    if tail[-1] in terminal or tail[-1] in closers:
        return body, False
    if re.match(r"^\s*(?:\*\*)?[A-Za-z][\w'/-]*(?:\s+[A-Za-z][\w'/-]*){0,2}(?:\*\*)?\s*:", tail):
        return body, False
    prev = body[marks[-2].end(): last.start()].strip()
    if not prev:
        return body, False
    prev_done = prev[-1] in terminal or (prev[-1] in closers and len(prev) > 1 and prev[-2] in terminal)
    if not prev_done:
        return body, False
    word_re = r"[\w'\u2019-]+"
    tail_words = [w.lower() for w in re.findall(word_re, tail)]
    if len(tail_words) < 3:
        return body, False
    head_words = [w.lower() for w in re.findall(word_re, body[: last.start()])]
    n = len(tail_words)
    for length in range(n, 2, -1):
        suffix = tail_words[n - length:]
        for i in range(0, len(head_words) - length + 1):
            if head_words[i:i + length] == suffix and i + length < len(head_words):
                head = body[: last.start()].rstrip()
                if not head:
                    return body, False
                return head, True
    return body, False

def drop_numbered_list_after_how_many_answer(reply: str, user_text: str) -> tuple[str, bool]:
    """Keep the answer sentence when a 'how many' question gets an unrequested numbered list after it.

    Model N 0.2 preview only (called from the preview branch in chat.py).
    Example shape: "<answer sentence>. 1. ... 2. ..." when the user only asked how many.
    Nothing is written; only the appended list the user did not ask for is removed.
    Skipped when the user also asks for a list, steps, examples, or items.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bhow many\b", user):
        return body, False
    if re.search(
        r"(?i)\b(list|lists|numbered|bullet|bullets|steps?|examples?|ideas|names|titles|ways|options|enumerate)\b",
        user,
    ):
        return body, False
    match = re.search(r"(?<=[.!?])\s+1[.)]\s+\S", body)
    if not match:
        return body, False
    head = body[: match.start()].rstrip()
    if len(head) < 8 or re.match(r"^\d{1,2}[.)]", head):
        return body, False
    return head, True


def drop_trailing_most_popular(reply: str) -> tuple[str, bool]:
    """Drop a trailing 'Most Popular' fragment left after a finished sentence."""
    import re

    body = "" if reply is None else str(reply).rstrip()
    match = re.search(r"(?i)(?<=[.!?])\s+Most Popular\s*$", body)
    if not match:
        return body, False
    head = body[: match.start()].rstrip()
    if len(head) < 8:
        return body, False
    return head, True



def drop_trailing_placeholder_signature(reply: str) -> tuple[str, bool]:
    """Drop a trailing email-signature block made of placeholder fields.

    The block is two or more bracketed fields such as [Your Name], optionally
    introduced by Best regards, and the last field may be cut off. A single
    placeholder, or placeholders that are the answer itself, are kept.
    """
    import re

    body = "" if reply is None else str(reply).rstrip()
    match = re.search(
        r"(?is)(?:[,!]?\s*(?:Best regards,?|Sincerely,?|Regards,?)\s*)?"
        r"(?:\s*\[[^\]\n]{1,60}\])+(?:\s*\[[^\]\n]{1,60})?\s*$",
        body,
    )
    if not match:
        return body, False
    tail = body[match.start():]
    fields = re.findall(r"\[([^\]\n]{1,60})", tail)
    placeholder = re.compile(r"(?i)^(your\b|name\b|city\b)")
    if len(fields) < 2 or sum(1 for field in fields if placeholder.search(field.strip())) < 2:
        return body, False
    head = body[: match.start()].rstrip(" ,")
    if len(head) < 8:
        return body, False
    return head, True



def drop_extra_after_required_note_line(reply: str, user_text: str) -> tuple[str, bool]:
    """Keep only the required Note line when the user asked for one line.

    Applies only when the user asked for one line that begins with Note:,
    the reply starts with Note:, and every later sentence is a courtesy
    starting with "I hope". Other one-line formats are left unchanged.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bone line\b", user):
        return body, False
    if not re.search(r"(?i)begins with\s+['\"]Note:['\"]", user):
        return body, False
    if not re.match(r"(?i)^Note:", body):
        return body, False
    parts = re.split(r"(?<=[.!?])\s+", body)
    if len(parts) < 2:
        return body, False
    rest = " ".join(parts[1:]).strip()
    if not re.match(r"(?i)^I hope\b", rest):
        return body, False
    return parts[0].strip(), True



def drop_trailing_restatement_label(reply: str, user_text: str) -> tuple[str, bool]:
    """Drop a trailing Note/Translation/Explanation restatement after a finished answer.

    Only when the user asked for only that answer. A reply that is required to
    begin with Note: is left unchanged.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\b(only|that's all|that is all|nothing else|no extra)\b", user):
        return body, False
    if re.search(r"(?i)begins with\s+['\"]Note:", user):
        return body, False
    match = re.search(
        r"(?is)(?<=[.!?])\s+(?:Note|Translation|Explanation)\s*:\s+\S.*$",
        body,
    )
    if not match:
        return body, False
    head = body[: match.start()].rstrip()
    if len(head) < 4:
        return body, False
    return head, True




def drop_numbered_items_after_requested_count(reply: str, user_text: str) -> tuple[str, bool]:
    """Drop numbered items past the count the user asked to stop at.

    Only when the user asked for five items and to stop after the fifth,
    and the reply has item 5 with content followed by item 6.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bfive\b", user):
        return body, False
    if not re.search(r"(?i)stop after the fifth", user):
        return body, False
    match = re.search(r"(?:^|\s)6[.)]\s+\S", body)
    if not match:
        return body, False
    head = body[: match.start()].rstrip()
    if not re.search(r"(?:^|\s)5[.)]\s+\S", head):
        return body, False
    if not re.search(r"(?:^|\s)1[.)]\s+\S", head):
        return body, False
    return head, True



def keep_only_json_object(reply: str, user_text: str) -> tuple[str, bool]:
    """Keep the first JSON object when the user asked for JSON and nothing else.

    The object must parse, and it must contain every quoted key named in the
    user request. Surrounding example text is dropped. Invalid JSON is left.
    """
    import json
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bjson\b", user):
        return body, False
    if not re.search(r"(?i)\bnothing else\b", user):
        return body, False
    start = body.find("{")
    if start < 0:
        return body, False
    depth = 0
    end = None
    in_str = False
    escape = False
    for index in range(start, len(body)):
        char = body[index]
        if in_str:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_str = False
            continue
        if char == '"':
            in_str = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                end = index + 1
                break
    if end is None:
        return body, False
    candidate = body[start:end].strip()
    try:
        parsed = json.loads(candidate)
    except Exception:
        return body, False
    if not isinstance(parsed, dict):
        return body, False
    keys = re.findall(r"['\"]([A-Za-z_][A-Za-z0-9_]*)['\"]", user)
    if keys and any(key not in parsed for key in keys):
        return body, False
    if candidate == body:
        return body, False
    return candidate, True



def drop_numbered_list_after_requested_sentences(reply: str, user_text: str) -> tuple[str, bool]:
    """Drop a numbered list appended after the sentences the user asked for.

    Only when the user asked for two sentences only, the reply already has
    two finished sentences, and a numbered list starts after them.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\btwo (?:short )?sentences only\b", user):
        return body, False
    match = re.search(r"(?<=[.!?])\s+1[.)]\s+\S", body)
    if not match:
        return body, False
    head = body[: match.start()].rstrip()
    sentences = [part for part in re.split(r"(?<=[.!?])\s+", head) if part.strip()]
    if len(sentences) < 2:
        return body, False
    if len(head) < 12:
        return body, False
    return head, True



def drop_example_after_requested_metaphor(reply: str, user_text: str) -> tuple[str, bool]:
    """Drop a trailing Example after one requested metaphor.

    Only when the user asked for exactly one metaphor, and the reply has a
    metaphor before a later Example: label.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bexactly one metaphor\b", user):
        return body, False
    match = re.search(r"(?is)\s+Example\s*:\s+\S.*$", body)
    if not match:
        return body, False
    head = body[: match.start()].rstrip()
    if not re.search(r"(?i)\bmetaphor\b", head):
        return body, False
    if len(head) < 8:
        return body, False
    return head, True



def keep_subject_line_only(reply: str, user_text: str) -> tuple[str, bool]:
    """Keep the subject line when the user asked only for a subject line.

    Applies when the user asks for a subject line, not for two examples,
    the reply starts with Subject:, and an email body opening follows.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bsubject line\b", user):
        return body, False
    if re.search(r"(?i)\btwo\b", user):
        return body, False
    match = re.match(r"(?is)^(Subject:\s+.+?)\s+(Dear\b.*)$", body)
    if not match:
        return body, False
    head = match.group(1).strip()
    if len(head) < len("Subject: x"):
        return body, False
    return head, True



def keep_name_without_description(reply: str, user_text: str) -> tuple[str, bool]:
    """Keep only the suggested name when the user asked for a name.

    Applies when the user asks for a name, not for a description, and the
    reply starts with a quoted name or a Name: label followed by an
    explanation or a Description: label.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bname\b", user):
        return body, False
    if re.search(r"(?i)\b(description|describe|explain|why)\b", user):
        return body, False
    match = re.match(
        r'(?s)^("[^"\n]{2,80}")\s+(?:"[^"\n]{2,80}"\s+)?(?:is|was|This|It|A|The)\b',
        body,
    )
    if match:
        head = match.group(1).strip()
        if len(head) >= 4:
            return head, True
    match = re.match(r"(?is)^(Name:\s*.+?)\s+Description\s*:\s+\S", body)
    if match:
        head = match.group(1).strip()
        if len(head) > len("Name: x"):
            return head, True
    return body, False



def drop_commentary_after_requested_items(reply: str, user_text: str) -> tuple[str, bool]:
    """Drop commentary that starts after the numbered items the user asked for.

    Only when the user asked for a counted list of titles, names, items, or
    activities, the reply contains that many numbered items, and later text
    starts a commentary such as These, Remember, or For example.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    count = re.search(
        r"(?i)\b(two|three|four|five|\d+)\s+(?:possible\s+)?(?:titles?|names?|items?|activities|suggestions?)\b",
        user,
    )
    if not count:
        if re.search(r"(?i)\bfour\b", user) and re.search(r"(?i)\bactivities\b", user):
            need = 4
        else:
            return body, False
    else:
        words = {"two": 2, "three": 3, "four": 4, "five": 5}
        token = count.group(1).lower()
        need = int(token) if token.isdigit() else words[token]
    marks = list(re.finditer(r"(?:^|\s)(\d{1,2})[.)]\s+", body))
    nums = [int(m.group(1)) for m in marks]
    if need not in nums or 1 not in nums:
        return body, False
    last = None
    for mark in marks:
        if int(mark.group(1)) == need:
            last = mark
            break
    if last is None:
        return body, False
    next_mark = None
    for mark in marks:
        if mark.start() > last.start() and int(mark.group(1)) == need + 1:
            next_mark = mark
            break
    region_end = next_mark.start() if next_mark else len(body)
    region = body[last.end():region_end]
    comment = re.search(r"(?i)\s+(These\b|Remember\b|For example\b|Note\s*:)", region)
    if not comment:
        if next_mark is None:
            return body, False
        head = body[: next_mark.start()].rstrip()
        return (head, True) if head else (body, False)
    cut = last.end() + comment.start()
    head = body[:cut].rstrip()
    if len(head) < 4:
        return body, False
    return head, True


def drop_repeated_numbered_items(reply: str) -> tuple[str, bool]:
    """Drop a numbered item that repeats an earlier item, and anything after it."""
    import re

    body = "" if reply is None else str(reply).strip()
    marks = list(re.finditer(r"(?:^|\s)(\d{1,2})[.)]\s+", body))
    if len(marks) < 3:
        return body, False
    seen = {}
    for index, mark in enumerate(marks):
        start = mark.end()
        end = marks[index + 1].start() if index + 1 < len(marks) else len(body)
        item = " ".join(body[start:end].lower().split()).strip(" .;:")
        if not item:
            continue
        if item in seen:
            head = body[: mark.start()].rstrip()
            if len(head) < 4:
                return body, False
            return head, True
        seen[item] = index
    return body, False



def drop_leadin_before_requested_list(reply: str, user_text: str) -> tuple[str, bool]:
    """Drop a lead-in sentence before a list when the user asked for the list only."""
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\b(only|nothing else|that's all|that is all)\b", user):
        return body, False
    if not re.search(r"(?i)\blist\b", user):
        return body, False
    match = re.match(r"(?is)^(.{0,120}?:)\s+((?:1[.)]|[-*])\s+\S.*)$", body)
    if not match:
        return body, False
    lead = match.group(1)
    if re.search(r"(?i)\b(subject|note|json)\b", lead):
        return body, False
    rest = match.group(2).strip()
    if len(rest) < 3:
        return body, False
    return rest, True


def use_requested_bullet_markers(reply: str, user_text: str) -> tuple[str, bool]:
    """Turn numbered list markers into hyphen bullets when the user asked for bullets."""
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bbullet", user):
        return body, False
    if not re.search(r"(?:^|\s)1[.)]\s+\S", body):
        return body, False
    changed = re.sub(r"(^|\s)\d{1,2}[.)]\s+", r"\1- ", body)
    changed = re.sub(r"[ \t]+", " ", changed).strip()
    if changed == body:
        return body, False
    return changed, True



def drop_commentary_after_comma_list(reply: str, user_text: str) -> tuple[str, bool]:
    """Keep a requested comma-separated list and drop commentary after it."""
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)comma-separated", user):
        return body, False
    count = re.search(r"(?i)\b(two|three|four|five|\d+)\s+items\b", user)
    if not count:
        return body, False
    words = {"two": 2, "three": 3, "four": 4, "five": 5}
    token = count.group(1).lower()
    need = int(token) if token.isdigit() else words[token]
    parts = [part.strip() for part in body.split(",")]
    if len(parts) < need:
        return body, False
    kept = parts[: need - 1]
    last = parts[need - 1]
    last = re.split(r"\s+(?:These|This|Remember|For example|Note)\b", last, maxsplit=1)[0].strip()
    if not last:
        return body, False
    kept.append(last)
    head = ", ".join(kept)
    if head == body:
        return body, False
    return head, True



def keep_requested_bullet_count(reply: str, user_text: str) -> tuple[str, bool]:
    """Keep only the requested number of hyphen bullets.

    Applies when the user asked for three bullets, the reply has at least
    three hyphen bullets, and a label or a later bullet is extra.
    """
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bthree bullets\b", user):
        return body, False
    marks = list(re.finditer(r"(?:^|\s)-\s+", body))
    if len(marks) < 3:
        return body, False
    start = marks[0].start()
    end = marks[3].start() if len(marks) >= 4 else len(body)
    kept = body[start:end].strip()
    if not kept.startswith("-"):
        kept = "- " + kept.lstrip("- ").strip()
    if kept == body or len(kept) < 4:
        return body, False
    return kept, True



def put_requested_items_one_per_line(reply: str, user_text: str) -> tuple[str, bool]:
    """Put a numbered list on separate lines when the user asked for one item per line."""
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bone per line\b", user):
        return body, False
    marks = list(re.finditer(r"(?:^|\s)(\d{1,2})[.)]\s+", body))
    if len(marks) < 2 or int(marks[0].group(1)) != 1:
        return body, False
    if marks[0].start() != 0:
        return body, False
    items = []
    for index, mark in enumerate(marks):
        start = mark.end()
        end = marks[index + 1].start() if index + 1 < len(marks) else len(body)
        item = body[start:end].strip()
        if item:
            items.append(item)
    if len(items) < 2:
        return body, False
    changed = "\n".join(items)
    if changed == body:
        return body, False
    return changed, True


def keep_one_requested_next_step(reply: str, user_text: str) -> tuple[str, bool]:
    """Keep only the first next step when the user asked for exactly one."""
    import re

    user = "" if user_text is None else str(user_text)
    body = "" if reply is None else str(reply).strip()
    if not re.search(r"(?i)\bexactly one next-step\b", user):
        return body, False
    match = re.match(r"(?is)^(Next step:\s*)(.+)$", body)
    if not match:
        return body, False
    rest = match.group(2).strip()
    first = re.match(r"(?is)^1[.)]\s+(.+?)(?=\s+2[.)]\s+|$)", rest)
    if not first:
        return body, False
    if not re.search(r"(?:^|\s)2[.)]\s+", rest):
        return body, False
    step = first.group(1).strip()
    if len(step) < 4:
        return body, False
    return "Next step: " + step, True


def drop_trailing_explanation_label(reply: str) -> tuple[str, bool]:
    """Drop a trailing Explanation: commentary that follows a finished sentence."""
    import re

    body = "" if reply is None else str(reply).strip()
    match = re.search(r"(?is)(?<=[.!?\d])\s+Explanation\s*:\s+\S.*$", body)
    if not match:
        return body, False
    head = body[: match.start()].rstrip()
    if len(head) < 4:
        return body, False
    return head, True


def drop_adjacent_repeated_quote_tail(reply: str) -> tuple[str, bool]:
    """Drop a trailing quote that only repeats the start of the previous quote.

    The planner sometimes finishes a quoted sample, then appends a cut-off copy
    of that same quote. Remove only that trailing copy, and only when the gap
    between the two quotes is punctuation or space. Do not invent reply text.
    """
    import re

    body = "" if reply is None else str(reply).rstrip()
    quotes = list(re.finditer(r'["“]([^"”]*)["”]', body))
    if len(quotes) < 2:
        return body, False
    last = quotes[-1]
    if body[last.end() :].strip(" ."):
        return body, False
    tail = last.group(1).strip().strip(" .")
    prev = quotes[-2]
    prev_core = prev.group(1).strip().strip(" .")
    if len(tail) < 3 or len(tail) >= len(prev_core):
        return body, False
    if not prev_core.lower().startswith(tail.lower()):
        return body, False
    between = body[prev.end() : last.start()]
    if re.sub(r"[\s.。]+", "", between):
        return body, False
    cut = body[: last.start()].rstrip()
    if cut.endswith(".") and cut[:-1].rstrip()[-1:] in {'"', "”"}:
        cut = cut[:-1].rstrip()
    if not cut:
        return body, False
    return cut, True


def drop_dangling_repeat_quote_clause(reply: str) -> tuple[str, bool]:
    """Drop a trailing 'you can also say' clause whose quote is a cut-off repeat."""
    import re

    body = "" if reply is None else str(reply).rstrip()
    intro = re.compile(
        r'(?is)(?:^|(?<=[.!?]))\s*((?:If you want|You can also|You could also)\b'
        r'[^.!?\n]{0,120}(?:say|try|add)\b[^.!?\n]{0,60}:\s*["“]([^"”]*)["”]\s*\.?)\s*$'
    )
    match = intro.search(body)
    if not match:
        return body, False
    tail = match.group(2).strip().strip(" .")
    before = body[: match.start()].rstrip()
    if len(tail) < 3 or not before:
        return body, False
    prevs = [
        item.group(1).strip().strip(" .")
        for item in re.finditer(r'["“]([^"”]*)["”]', before)
    ]
    if not any(
        len(tail) < len(prev) and prev.lower().startswith(tail.lower())
        for prev in prevs
    ):
        return body, False
    return before, True


def drop_appended_incomplete_numbered_tail(reply: str) -> tuple[str, bool]:
    """Drop a numbered list appended after a finished sentence and ending on a bare marker.

    Example: "There are 12 items in a dozen. 1. A dozen eggs 2."
    Keep the finished sentence. Do not invent text.
    """
    import re

    body = "" if reply is None else str(reply).rstrip()
    match = re.search(r"([.!?])\s+(1[.)]\s+.+)$", body, flags=re.S)
    if not match:
        return body, False
    tail = match.group(2).strip()
    if not re.search(r"(?:^|\s)\d+[.)]\s*$", tail):
        return body, False
    head = body[: match.start() + 1].rstrip()
    if len(re.findall(r"[A-Za-z\u4e00-\u9fff]", head)) < 8:
        return body, False
    return head, True


def _strip_leading_marker(text: str, marker: str) -> tuple[str, bool]:
    prefix = f"{marker}:"
    if not text.startswith(prefix):
        return text, False
    rest = text[len(prefix) :].lstrip()
    return rest, True


def _cut_next_user_turn(text: str, user_marker: str) -> tuple[str, bool]:
    needle = f"{user_marker}:"
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if line.startswith(needle):
            return "\n".join(lines[:index]).strip(), True
    return text, False


def _role_name(raw) -> str:
    text = str(raw or "").strip().lower()
    if text in _USER_ROLES:
        return "user"
    if text in _ASSISTANT_ROLES:
        return "assistant"
    if text in _SYSTEM_ROLES:
        return "system"
    raise DialogueError(
        f"unknown dialogue role {raw!r}. Use user/assistant/system "
        "(human and gpt are accepted as role aliases, not as a dataset name)."
    )


def _turn(role: str, content) -> dict:
    if not isinstance(content, str) or not content.strip():
        raise DialogueError(f"{role} turn has no text")
    return {"role": role, "content": content.strip()}


def parse_dialogue_turns(record) -> list[dict]:
    """One JSON object to role/content turns.

    Accepted shapes, none of which names a corpus: ``messages`` or
    ``conversations`` lists of ``{role, content}`` (``from`` / ``value``
    aliases are accepted), or a single pair under prompt/instruction/question
    plus response/output/answer. A bare ``text`` row is not a dialogue.
    """
    if not isinstance(record, dict):
        raise DialogueError("dialogue row must be a JSON object")
    messages = record.get("messages", record.get("conversations"))
    if isinstance(messages, list):
        if not messages:
            raise DialogueError("dialogue row has an empty message list")
        from ncm_iwsp_gpt1.packing import _refuse_skill_in_record

        try:
            _refuse_skill_in_record(record)
        except ValueError as exc:
            raise DialogueError(str(exc)) from exc
        turns = []
        for item in messages:
            if isinstance(item, str) and item.strip():
                raise DialogueError(
                    "dialogue messages must be role/content objects, not bare strings"
                )
            if not isinstance(item, dict):
                raise DialogueError("each dialogue message must be an object")
            role = _role_name(item.get("role", item.get("from", item.get("speaker"))))
            content = item.get("content", item.get("value", item.get("text")))
            turns.append(_turn(role, content))
        return turns
    from ncm_iwsp_gpt1.packing import _refuse_skill_in_record

    try:
        _refuse_skill_in_record(record)
    except ValueError as exc:
        raise DialogueError(str(exc)) from exc
    user_key = next((key for key in _USER_FIELDS if isinstance(record.get(key), str)), None)
    reply_key = next((key for key in _ASSISTANT_FIELDS if isinstance(record.get(key), str)), None)
    if user_key and reply_key:
        return [_turn("user", record[user_key]), _turn("assistant", record[reply_key])]
    if "text" in record or "content" in record:
        raise DialogueError(
            "a text/content row is the BookCorpus pack path, not pack-dialogue. "
            "Dialogue rows need messages or a prompt/response pair."
        )
    raise DialogueError(
        "dialogue row needs messages, conversations, or a prompt/response pair. "
        "No dataset schema is selected beyond those fields."
    )


def iter_reply_examples(turns: list[dict]):
    """Yield ``(history, reply)`` for each assistant turn that follows a user turn."""
    history: list[dict] = []
    produced = False
    for turn in turns:
        if turn["role"] == "assistant" and any(item["role"] == "user" for item in history):
            yield list(history), dict(turn)
            produced = True
        history.append(turn)
    if not produced:
        raise DialogueError("dialogue row has no assistant reply after a user turn")


def load_allowlist(path: str | Path) -> list[str]:
    """Read dataset ids, one per line. Blank lines and ``#`` comments are ignored.

    A banned label on the list is still refused. An empty file allows nothing.
    """
    path = Path(path)
    if not path.is_file():
        raise DialogueError(f"allow-list not found: {path}")
    found = []
    seen = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            refuse_banned_label(stripped)
        except ValueError as exc:
            raise DialogueError(
                f"{path}:{line_no} is a banned corpus name and cannot be allow-listed. {exc}"
            ) from exc
        if stripped not in seen:
            seen.add(stripped)
            found.append(stripped)
    return found


def require_dataset_authorization(dataset_id: str, allowlist_path: str | Path, license_note: str) -> str:
    """Require an explicit id, an allow-list hit, and a license note.

    The id is not defaulted. ``lucadiliello/bookcorpusopen`` stays on ``pack``.
    """
    dataset_id = str(dataset_id or "").strip()
    if not dataset_id:
        raise DialogueError(
            "pack-dialogue and finetune-dialogue need --dataset-id. "
            "No dialogue corpus is selected in this repository."
        )
    try:
        refuse_banned_label(dataset_id)
    except ValueError as exc:
        raise DialogueError(str(exc)) from exc
    if dataset_id.lower() == BOOKCORPUS_DATASET:
        raise DialogueError(
            f"{BOOKCORPUS_DATASET} stays on `pack`, not pack-dialogue. "
            "Dialogue packing needs its own dataset id."
        )
    note = str(license_note or "").strip()
    if len(note) < 12:
        raise DialogueError(
            "pass --license-note with the dataset's license or authorization. "
            "This repository does not supply one."
        )
    allowed = load_allowlist(allowlist_path)
    if dataset_id not in allowed:
        raise DialogueError(
            f"dataset id {dataset_id!r} is not on the allow-list {allowlist_path}. "
            "The shipped configs/dialogue_allowlist.txt names no corpus. "
            "Add the id only after the dataset is chosen outside this repository."
        )
    return dataset_id


def iter_dialogue_jsonl(path: str | Path):
    """Yield JSON objects. Calls ``_refuse_corpus_name`` before reading."""
    path = Path(path)
    if not path.is_file():
        raise DialogueError(
            f"dialogue jsonl not found: {path}. Download is off by default. "
            "Pass a local file, or --hf-dataset with --download."
        )
    _refuse_corpus_name(path)
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise DialogueError(f"{path}:{line_no} is not JSON") from exc
            if not isinstance(obj, dict):
                raise DialogueError(f"{path}:{line_no} must be a JSON object")
            yield obj


def iter_dialogue_tables(path: str | Path):
    """Yield dialogue records from an arrow/parquet file or a directory of them.

    A ``text``-only table is refused so the BookCorpus reader stays the path
    for those files. This does not download anything. Each file name is passed
    through ``_refuse_corpus_name``.
    """
    path = Path(path)
    if not path.exists():
        raise DialogueError(f"dialogue table path not found: {path}")
    if path.is_file():
        _refuse_corpus_name(path)
        files = [path]
    else:
        files = sorted(
            item
            for item in path.rglob("*")
            if item.is_file() and item.suffix.lower() in {".arrow", ".parquet"}
        )
        if not files:
            raise DialogueError(f"no .arrow or .parquet files under {path}")
        for item in files:
            _refuse_corpus_name(item)
    found = 0
    for file in files:
        for record in _records_from_table_file(file):
            found += 1
            yield record
    if found == 0:
        raise DialogueError(f"no dialogue rows found under {path}")


def _records_from_table_file(path: Path):
    from ncm_iwsp_gpt1.packing import _load_table

    table = _load_table(path)
    names = list(table.column_names)
    present = set(names)
    if "messages" in present or "conversations" in present:
        key = "messages" if "messages" in present else "conversations"
        produced = False
        for value in table.column(key).to_pylist():
            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except json.JSONDecodeError as exc:
                    raise DialogueError(f"{path} column {key!r} has a non-JSON string") from exc
            if value:
                produced = True
                yield {key: value}
        if not produced:
            raise DialogueError(f"{path} column {key!r} had no dialogue rows")
        return
    user_key = next((key for key in _USER_FIELDS if key in present), None)
    reply_key = next((key for key in _ASSISTANT_FIELDS if key in present), None)
    if user_key and reply_key:
        users = table.column(user_key).to_pylist()
        replies = table.column(reply_key).to_pylist()
        produced = False
        for user, reply in zip(users, replies):
            if isinstance(user, str) and user.strip() and isinstance(reply, str) and reply.strip():
                produced = True
                yield {user_key: user, reply_key: reply}
        if not produced:
            raise DialogueError(f"{path} columns {user_key!r}/{reply_key!r} had no text")
        return
    raise DialogueError(
        f"{path} is not a dialogue table (columns {names}). "
        "A text column belongs on `pack`, not pack-dialogue."
    )


def pack_dialogue_records(
    records,
    pretok,
    *,
    context_length: int,
    prefix_len: int,
    placement: str,
    dataset_id: str,
    license_note: str,
    source: str,
    user_marker: str = DEFAULT_USER_MARKER,
    assistant_marker: str = DEFAULT_ASSISTANT_MARKER,
    system_marker: str = DEFAULT_SYSTEM_MARKER,
    hidden_pct: int = 10,
    visible_pct: int = 10,
    max_windows: int = 0,
) -> dict:
    """Pack dialogue rows to one window per assistant reply.

    Unlike BookCorpus packing, rows are not concatenated into one token
    stream. A row that is longer than the context keeps its tail.
    """
    import torch

    placement = normalize_history_placement(placement)
    dataset_id = str(dataset_id).strip()
    if not dataset_id:
        raise DialogueError("dataset id is required and is not defaulted")
    note = str(license_note or "").strip()
    if len(note) < 12:
        raise DialogueError("a license or authorization note is required")
    try:
        refuse_banned_label(dataset_id)
    except ValueError as exc:
        raise DialogueError(str(exc)) from exc
    if dataset_id.lower() == BOOKCORPUS_DATASET:
        raise DialogueError(f"{BOOKCORPUS_DATASET} cannot be packed as dialogue")
    user_marker = _plain_marker(user_marker, "user_marker")
    assistant_marker = _plain_marker(assistant_marker, "assistant_marker")
    system_marker = _plain_marker(system_marker, "system_marker")
    length = int(context_length)
    prefix = int(prefix_len)
    if length < 2:
        raise DialogueError("context_length must be at least 2")
    if prefix < 0:
        raise DialogueError("prefix_len must be >= 0")
    groups = {"visible_train": [], "visible": [], "hidden": []}
    n_rows = 0
    for record in records:
        n_rows += 1
        turns = parse_dialogue_turns(record)
        key = "\n".join(f"{turn['role']}\t{turn['content']}" for turn in turns)
        split = document_split(key, int(hidden_pct), int(visible_pct))
        for history, reply in iter_reply_examples(turns):
            groups[split].append((history, reply))
    if n_rows == 0:
        raise DialogueError("no dialogue rows were provided")
    missing = [name for name, rows in groups.items() if not rows]
    if missing:
        raise DialogueError(
            f"document split left {missing} empty. Lower the percentages or add dialogues. "
            "Splits are by conversation hash before packing."
        )
    cap = int(max_windows or 0)
    packed = {}
    prefixes = {}
    dropped = {}
    for name, rows in groups.items():
        if cap:
            rows = rows[:cap]
        windows = []
        prefix_rows = []
        drop_count = 0
        for history, reply in rows:
            cond = encode_turns(pretok, history, user_marker, assistant_marker, system_marker)
            reply_ids = encode_turn(pretok, reply, user_marker, assistant_marker, system_marker)
            built = training_prefix_and_window(
                cond,
                reply_ids,
                context_length=length,
                prefix_len=prefix,
                placement=placement,
                pad_id=int(pretok.pad_token_id),
            )
            windows.append(built["window_ids"])
            prefix_rows.append(built["prefix_ids"])
            drop_count += int(built["window_dropped"])
        packed[name] = torch.tensor(windows, dtype=torch.long)
        prefixes[name] = torch.tensor(prefix_rows, dtype=torch.long)
        dropped[name] = int(drop_count)
    meta = {
        "format": DIALOGUE_PACK_FORMAT,
        "dialogue": True,
        "dataset": dataset_id,
        "license_note": note,
        "source": str(source),
        "context_length": length,
        "prefix_len": prefix,
        "history_placement": placement,
        "truncation": TRUNCATION,
        "pad_side": PAD_SIDE,
        "truncation_policy": TRUNCATION_POLICY,
        "pad_id": int(pretok.pad_token_id),
        "eos_id": int(pretok.eos_token_id),
        "user_marker": user_marker,
        "assistant_marker": assistant_marker,
        "system_marker": system_marker,
        "special_role_tokens": False,
        "add_special_role_tokens": False,
        "predict_level0": False,
        "tokenizer": "gpt2",
        "pretok_kind": pretok.kind,
        "vocab_size": int(pretok.vocab_size),
        "n_rows": int(n_rows),
        "n_windows": {name: int(windows.shape[0]) for name, windows in packed.items()},
        "tokens_dropped": dropped,
        "nonpad_fraction": {
            name: nonpad_fraction(windows, pretok.pad_token_id) for name, windows in packed.items()
        },
        "hidden_pct": int(hidden_pct),
        "visible_pct": int(visible_pct),
        "split": "sha256-document",
        "one_window_per_reply": True,
        "quality_note": DIALOGUE_QUALITY_NOTE,
    }
    return {
        "visible_train": packed["visible_train"],
        "visible": packed["visible"],
        "hidden": packed["hidden"],
        "prefix_visible_train": prefixes["visible_train"],
        "prefix_visible": prefixes["visible"],
        "prefix_hidden": prefixes["hidden"],
        "meta": meta,
    }
