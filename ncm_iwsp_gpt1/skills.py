"""Decode-side Agent Skills for the Model N 0.2 preview.

Progressive disclosure:
  Level 1 — catalog of name + description only (no bodies).
  Match the user request against that catalog before answering.
  Level 2 — if a catalog name matches, loading that SKILL.md is mandatory
  and blocking; load only by the exact catalog name. Invented names never
  load. No match means no skill.

Skills are off unless the caller asks. Discovery reads frontmatter only.
One SKILL.md body is loaded when a turn matches, then capped so it can sit
in the planner prompt. The 512-token generator never receives that body,
and this module does not write residual codes or frozen weights.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from ncm_iwsp_gpt1.tools.schema import TOOL_NAMES

# The planner context is about 2048 tokens. One skill has to share that
# window with the reply policy and the user turn. 1500 characters is one
# skill, not a library. The generator window stays 512 tokens and does not
# take this text.
MAX_SKILL_BODY_CHARS = 1500
MAX_FRONTMATTER_CHARS = 4096
MAX_DESCRIPTION_CHARS = 280
MAX_TRIGGERS = 12
MAX_TRIGGER_CHARS = 80

# Level-1 catalog lines for optional prompt use. Full descriptions stay in
# SkillMeta for matching. 80 chars was measured to fit TinyLlama ~2048 with
# policy alone; catalog + body together still do not fit that window.
CATALOG_DESC_CHARS_FOR_PROMPT = 80

# Optional staged-contract marker for splice_lm. Bodies that do not start
# with this prefix keep the ordinary skill wrapper.
STAGED_CONTRACT_PREFIX = "[STAGED_REQUIRED_STEP]"

_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    {
        "about",
        "after",
        "again",
        "analysis",
        "answer",
        "answers",
        "approach",
        "approaches",
        "asked",
        "before",
        "being",
        "check",
        "checked",
        "clear",
        "complex",
        "contain",
        "could",
        "draft",
        "first",
        "from",
        "have",
        "into",
        "issue",
        "issues",
        "method",
        "methods",
        "needs",
        "only",
        "problem",
        "problems",
        "question",
        "questions",
        "search",
        "should",
        "short",
        "specific",
        "start",
        "statement",
        "that",
        "their",
        "there",
        "these",
        "this",
        "those",
        "trees",
        "used",
        "using",
        "what",
        "when",
        "where",
        "which",
        "with",
        "would",
        "your",
    }
)
# Hyphenated compounds stay one token so "expert" does not hit "non-expert".
_TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class SkillError(ValueError):
    """The skills directory or a SKILL.md file cannot be used."""


@dataclass(frozen=True)
class SkillMeta:
    name: str
    description: str
    triggers: tuple
    tool: str | None
    path: str


@dataclass(frozen=True)
class LoadedSkill:
    name: str
    description: str
    triggers: tuple
    tool: str | None
    path: str
    body: str
    truncated: bool
    selected_by: str


def active_skills_directory(enabled, flag_value, config=None):
    """Return the directory only when skills are enabled.

    A config entry does not turn the preview on. ``flag_value`` is
    ``--skills-dir`` and wins over ``skills.directory``.
    """
    if not enabled:
        return None
    return resolve_skills_directory(flag_value, config)


def resolve_skills_directory(flag_value, config=None) -> Path:
    """Resolve the library directory. This does not read a SKILL.md file."""
    if flag_value is not None and str(flag_value).strip() != "":
        chosen = str(flag_value).strip()
    else:
        skills_cfg = {}
        if isinstance(config, dict):
            skills_cfg = config.get("skills") or {}
        if skills_cfg is None:
            skills_cfg = {}
        if not isinstance(skills_cfg, dict):
            raise SkillError("skills config must be a mapping")
        directory = skills_cfg.get("directory")
        if directory is None or (isinstance(directory, str) and not directory.strip()):
            raise SkillError(
                "skills directory is not set. Pass --skills-dir or set skills.directory in the config."
            )
        if not isinstance(directory, str):
            raise SkillError("skills.directory must be a path")
        chosen = directory.strip()
    path = Path(chosen)
    if not path.is_dir():
        raise SkillError("skills directory is missing: %s" % path)
    return path


def validate_skill_library(directory) -> list[SkillMeta]:
    """Startup validation of a skills library, with the same rules as index_skills.

    Runs before checkpoints open, so a missing or invalid library still fails
    closed. It shares the frontmatter parser but does not call
    read_skill_frontmatter: that call belongs to discovery and selection, which
    a greeting, refusal, or clarification stop must not trigger.
    """
    root = Path(directory)
    found = []
    seen = set()
    for path in _skill_files(root):
        meta = _parse_skill_frontmatter(path, library=root)
        _require_nonempty_body(path)
        if meta.name in seen:
            raise SkillError("invalid skill file %s: duplicate name %s" % (path, meta.name))
        seen.add(meta.name)
        found.append(meta)
    found.sort(key=lambda item: item.name)
    return found


def index_skills(directory) -> list[SkillMeta]:
    """Frontmatter for every skill. Bodies are not read."""
    root = Path(directory)
    found = []
    seen = set()
    for path in _skill_files(root):
        meta = read_skill_frontmatter(path, library=root)
        _require_nonempty_body(path)
        if meta.name in seen:
            raise SkillError("invalid skill file %s: duplicate name %s" % (path, meta.name))
        seen.add(meta.name)
        found.append(meta)
    found.sort(key=lambda item: item.name)
    return found


def build_skill_catalog(directory) -> list[SkillMeta]:
    """Level 1: name + description (+ triggers/tool metadata). Bodies are not read."""
    return index_skills(directory)


def catalog_names(catalog) -> frozenset:
    """Exact names that may be loaded. Invented names are rejected elsewhere."""
    return frozenset(item.name for item in catalog)


def format_skill_catalog(catalog, *, description_chars: int | None = None) -> str:
    """Render Level 1 only: skill name + description. No bodies.

    Descriptions longer than description_chars are truncated for prompt fit.
    Matching still uses the full SkillMeta.description from the catalog.
    """
    limit = CATALOG_DESC_CHARS_FOR_PROMPT if description_chars is None else int(description_chars)
    if limit < 16:
        raise SkillError("description_chars must be at least 16")
    lines = [
        "Skill catalog (name + description only). Bodies are not listed.",
        "Before answering, match the request against this list.",
        "If a skill matches, load its SKILL.md by the exact catalog name before answering.",
        "Do not invent skill names. If nothing matches, proceed with no skill.",
    ]
    for meta in catalog:
        desc = meta.description
        if len(desc) > limit:
            desc = desc[: max(0, limit - 3)].rstrip() + "..."
        lines.append("%s: %s" % (meta.name, desc))
    return "\n".join(lines)


SELECTION_DESC_CHARS = 80
SELECTION_NAME_MAX_TOKENS = 32


def selection_catalog_lines(catalog, *, description_chars=None):
    limit = SELECTION_DESC_CHARS if description_chars is None else int(description_chars)
    if limit < 16:
        raise SkillError("description_chars must be at least 16")
    rows = []
    for meta in catalog:
        desc = meta.description
        truncated = False
        if len(desc) > limit:
            desc = desc[: max(0, limit - 3)].rstrip() + "..."
            truncated = True
        rows.append((meta.name, "%s: %s" % (meta.name, desc), truncated))
    return rows


def format_selection_catalog(catalog, *, description_chars=None):
    rows = selection_catalog_lines(catalog, description_chars=description_chars)
    text = "\n".join(line for _name, line, _trunc in rows)
    meta = {
        "skill_count": len(rows),
        "names": [name for name, _line, _trunc in rows],
        "description_chars": SELECTION_DESC_CHARS if description_chars is None else int(description_chars),
        "truncated_descriptions": sum(1 for _n, _l, trunc in rows if trunc),
        "dropped_names": [],
    }
    return text, meta


def chunk_selection_catalog(catalog, *, description_chars=None, max_catalog_chars=5500):
    rows = selection_catalog_lines(catalog, description_chars=description_chars)
    chunks = []
    cur = []
    cur_names = []
    for name, line, trunc in rows:
        trial = cur + [(name, line, trunc)]
        trial_text = "\n".join(item[1] for item in trial)
        if cur and len(trial_text) > int(max_catalog_chars):
            text = "\n".join(item[1] for item in cur)
            chunks.append(
                {
                    "text": text,
                    "names": list(cur_names),
                    "truncated_descriptions": sum(1 for item in cur if item[2]),
                }
            )
            cur = [(name, line, trunc)]
            cur_names = [name]
        else:
            cur = trial
            cur_names.append(name)
    if cur:
        text = "\n".join(item[1] for item in cur)
        chunks.append(
            {
                "text": text,
                "names": list(cur_names),
                "truncated_descriptions": sum(1 for item in cur if item[2]),
            }
        )
    return chunks


def parse_planned_skill_name(text, allowed_names):
    allowed = set(allowed_names)
    raw = str(text or "").strip()
    if not raw:
        return None
    first_line = ""
    for piece in raw.splitlines():
        if piece.strip():
            first_line = piece.strip()
            break
    parts = first_line.split() if first_line else []
    first_token = parts[0].strip(".,:;()[]{}") if parts else ""
    if first_token.lower() == "none":
        return None
    lower_map = {name.lower(): name for name in allowed}
    if first_token in allowed:
        return first_token
    if first_token.lower() in lower_map:
        return lower_map[first_token.lower()]
    hits = []
    for name in sorted(allowed, key=len, reverse=True):
        pattern = r"(?<![a-z0-9-])" + re.escape(name) + r"(?![a-z0-9-])"
        if re.search(pattern, raw, flags=re.IGNORECASE):
            hits.append(name)
    if not hits:
        if re.search(r"(?<![a-z0-9-])none(?![a-z0-9-])", raw, flags=re.IGNORECASE):
            return None
        return None
    positions = []
    for name in hits:
        m = re.search(r"(?<![a-z0-9-])" + re.escape(name) + r"(?![a-z0-9-])", raw, flags=re.IGNORECASE)
        if m:
            positions.append((m.start(), name))
    positions.sort()
    return positions[0][1] if positions else None


def skill_selection_system_message(catalog_text):
    body = (
        "You are choosing one Agent Skill from a catalog.\n"
        "Available Skills list (name + description only; no bodies):\n"
        "{catalog}\n\n"
        "Instructions:\n"
        "1. Read the user request.\n"
        "2. Check the Available Skills list above.\n"
        "3. If the request is about enforcing an already-running staged causal protocol "
        "(Stage gates, DAG confirmation, skill-file vs memory, refusing an invalid Stage-4 shortcut), "
        "prefer causal-command-reasoner over specialist Bayesian or robotics skills.\n"
        "4. If exactly one skill matches, output that skill's exact name slug.\n"
        "5. If none match, output NONE.\n"
        "6. Output only the slug or NONE. No sentences. No punctuation. No explanation.\n"
        "Valid example outputs: causal-command-reasoner\n"
        "Valid example outputs: NONE\n"
    ).format(catalog=str(catalog_text))
    return {"role": "system", "content": body}


def match_skill_by_declared_phrase(user_text: str, catalog) -> SkillMeta | None:
    """Prefer a skill when the user text contains its own declared trigger
    or exact skill name as a whole phrase.

    Description-token overlap is ignored: that signal is too weak for a
    hard preference over catalog-constrained planner selection. When several
    skills match with the same trigger length and name hit, break the tie by
    the score vector descending and then skill name ascending.
    """
    folded = " ".join((user_text or "").lower().split())
    if not folded:
        return None
    ranked = []
    for meta in catalog:
        trigger_len = 0
        for trigger in meta.triggers:
            needle = " ".join(str(trigger).lower().split())
            if len(needle) >= 3 and _phrase_in_folded(needle, folded):
                trigger_len = max(trigger_len, len(needle))
        name_phrase = meta.name.replace("-", " ")
        name_hit = 1 if name_phrase and _phrase_in_folded(name_phrase, folded) else 0
        if trigger_len == 0 and name_hit == 0:
            continue
        ranked.append(((trigger_len, name_hit), meta))
    if not ranked:
        return None
    # General router skills yield only when a family skill also matched with a
    # declared-trigger length at least as long as the router's. Longest trigger
    # still wins when the router phrase is longer (e.g. "algorithm design" vs
    # "fenwick tree"). algorithms remains the routing umbrella otherwise.
    _ROUTER_YIELD = frozenset({"algorithms"})
    router_lens = [score[0] for score, meta in ranked if meta.name in _ROUTER_YIELD]
    family_lens = [
        score[0]
        for score, meta in ranked
        if meta.name not in _ROUTER_YIELD and score[0] > 0
    ]
    if router_lens and family_lens and max(family_lens) >= max(router_lens):
        ranked = [(score, meta) for score, meta in ranked if meta.name not in _ROUTER_YIELD]
    ranked.sort(key=lambda item: (-item[0][0], -item[0][1], item[1].name))
    best_score, best = ranked[0]
    tied = [meta for score, meta in ranked if score == best_score]
    match_skill_by_declared_phrase.last_tie_broken = False
    if len(tied) > 1:
        # Deterministic tie break: order tied skills by the full score vector
        # (trigger length, description score, name hit) descending, then by
        # skill name ascending, and take the first. The planner is not asked.
        _n1_df = _description_doc_freq(list(catalog))
        _n1_n = len(list(catalog))
        tied.sort(
            key=lambda meta: (
                -_score(folded, meta, doc_freq=_n1_df, index_size=_n1_n)[0],
                -_score(folded, meta, doc_freq=_n1_df, index_size=_n1_n)[1],
                -_score(folded, meta, doc_freq=_n1_df, index_size=_n1_n)[2],
                meta.name,
            )
        )
        match_skill_by_declared_phrase.last_tie_broken = True
        return tied[0]
    return best


def match_skill_from_catalog(user_text: str, catalog) -> SkillMeta | None:
    """Match the user request against Level-1 catalog metadata only."""
    return _choose(user_text, list(catalog))


def load_skill_by_name(
    name: str,
    directory,
    *,
    selected_by: str = "",
    already_loaded=None,
) -> LoadedSkill | None:
    """Blocking Level-2 load by exact catalog name.

    Returns None when the name is missing, empty, or not in the catalog
    (invented names never open a body). When already_loaded contains the
    name, the body is not read again and None is returned so callers do not
    reload.
    """
    if directory is None or str(directory).strip() == "":
        raise SkillError(
            "skills directory is not set. Pass --skills-dir or set skills.directory in the config."
        )
    wanted = str(name or "").strip()
    if not wanted or not _NAME.fullmatch(wanted):
        return None
    loaded_set = set(already_loaded or ())
    if wanted in loaded_set:
        return None
    catalog = build_skill_catalog(directory)
    allowed = catalog_names(catalog)
    if wanted not in allowed:
        return None
    chosen = next(item for item in catalog if item.name == wanted)
    body, truncated = _cap_body(read_skill_body(Path(chosen.path)))
    return LoadedSkill(
        name=chosen.name,
        description=chosen.description,
        triggers=chosen.triggers,
        tool=chosen.tool,
        path=chosen.path,
        body=body,
        truncated=truncated,
        selected_by=str(selected_by or ""),
    )


def select_and_load_by_keywords(
    user_text: str,
    directory,
    *,
    selected_by: str = "",
    already_loaded=None,
) -> LoadedSkill | None:
    """Legacy keyword scorer. Not used by the Model N 0.2 preview planner path."""
    if directory is None or str(directory).strip() == "":
        raise SkillError(
            "skills directory is not set. Pass --skills-dir or set skills.directory in the config."
        )
    catalog = build_skill_catalog(directory)
    chosen = match_skill_from_catalog(user_text, catalog)
    if chosen is None:
        return None
    return load_skill_by_name(
        chosen.name,
        directory,
        selected_by=selected_by or "keywords",
        already_loaded=already_loaded,
    )


def select_and_load(
    user_text: str,
    directory,
    *,
    selected_by: str = "",
    already_loaded=None,
    planned_name: str | None = None,
) -> LoadedSkill | None:
    """Blocking Level-2 load after a planner-planned catalog name.

    Preview path passes planned_name from the selection pass. Bodies load only
    through load_skill_by_name when the exact name is in the catalog.
    Without planned_name, nothing loads (keyword selection is not used here).
    """
    if directory is None or str(directory).strip() == "":
        raise SkillError(
            "skills directory is not set. Pass --skills-dir or set skills.directory in the config."
        )
    if planned_name is None or str(planned_name).strip() == "":
        return None
    return load_skill_by_name(
        str(planned_name).strip(),
        directory,
        selected_by=selected_by or "planner",
        already_loaded=already_loaded,
    )


def read_skill_frontmatter(path, *, library: Path | None = None) -> SkillMeta:
    """Parse the YAML header and stop. The markdown body is not returned."""
    return _parse_skill_frontmatter(path, library=library)


def _parse_skill_frontmatter(path, *, library: Path | None = None) -> SkillMeta:
    """Parse the YAML header and stop. The markdown body is not returned."""
    target = Path(path)
    if not target.is_file():
        raise SkillError("missing SKILL.md: %s" % target)
    try:
        handle = target.open("r", encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise SkillError("invalid skill file %s: not utf-8" % target) from exc
    except OSError as exc:
        raise SkillError("invalid skill file %s: %s" % (target, exc)) from exc
    lines = []
    try:
        with handle:
            first = handle.readline()
            if first.strip() != "---":
                raise SkillError("invalid skill file %s: missing frontmatter" % target)
            while True:
                line = handle.readline()
                if line == "":
                    raise SkillError("invalid skill file %s: frontmatter is not closed" % target)
                if line.strip() == "---":
                    break
                lines.append(line)
                if sum(len(item) for item in lines) > MAX_FRONTMATTER_CHARS:
                    raise SkillError("invalid skill file %s: frontmatter is too large" % target)
    except UnicodeDecodeError as exc:
        raise SkillError("invalid skill file %s: not utf-8" % target) from exc
    try:
        data = yaml.safe_load("".join(lines))
    except yaml.YAMLError as exc:
        raise SkillError("invalid skill file %s: %s" % (target, exc)) from exc
    if not isinstance(data, dict):
        raise SkillError("invalid skill file %s: frontmatter must be a mapping" % target)
    name = data.get("name")
    description = data.get("description")
    if not isinstance(name, str) or not _NAME.fullmatch(name.strip()):
        raise SkillError("invalid skill file %s: name must be a lowercase slug" % target)
    name = name.strip()
    if library is not None and target.parent.resolve() != Path(library).resolve():
        if target.parent.name != name:
            raise SkillError(
                "invalid skill file %s: name does not match the directory" % target
            )
    if not isinstance(description, str) or not description.strip():
        raise SkillError("invalid skill file %s: description is required" % target)
    description = " ".join(description.split())
    if len(description) > MAX_DESCRIPTION_CHARS:
        raise SkillError("invalid skill file %s: description is too long" % target)
    triggers = _triggers(data.get("triggers"), target)
    tool = _tool(data.get("tool"), target)
    return SkillMeta(
        name=name,
        description=description,
        triggers=tuple(triggers),
        tool=tool,
        path=str(target),
    )


def _require_nonempty_body(path: Path) -> None:
    """Fail when the markdown is empty. The body text is not kept."""
    target = Path(path)
    try:
        with target.open("r", encoding="utf-8") as handle:
            first = handle.readline()
            if first.strip() != "---":
                raise SkillError("invalid skill file %s: missing frontmatter" % target)
            while True:
                line = handle.readline()
                if line == "":
                    raise SkillError("invalid skill file %s: frontmatter is not closed" % target)
                if line.strip() == "---":
                    break
            while True:
                chunk = handle.read(256)
                if chunk == "":
                    raise SkillError("invalid skill file %s: empty body" % target)
                if chunk.strip():
                    return
    except UnicodeDecodeError as exc:
        raise SkillError("invalid skill file %s: not utf-8" % target) from exc
    except OSError as exc:
        raise SkillError("invalid skill file %s: %s" % (target, exc)) from exc


def read_skill_body(path) -> str:
    """Read one SKILL.md and return the markdown after the frontmatter."""
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise SkillError("invalid skill file %s: not utf-8" % target) from exc
    except OSError as exc:
        raise SkillError("invalid skill file %s: %s" % (target, exc)) from exc
    if not text.startswith("---"):
        raise SkillError("invalid skill file %s: missing frontmatter" % target)
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise SkillError("invalid skill file %s: frontmatter is not closed" % target)
    body = parts[2].strip()
    if not body:
        raise SkillError("invalid skill file %s: empty body" % target)
    return body


def _skill_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        raise SkillError("skills directory is missing: %s" % directory)
    files = []
    root_skill = directory / "SKILL.md"
    if root_skill.is_file():
        files.append(root_skill)
    try:
        children = sorted(directory.iterdir(), key=lambda item: item.name)
    except OSError as exc:
        raise SkillError("skills directory is missing: %s" % directory) from exc
    for child in children:
        if not child.is_dir():
            continue
        if child.name.startswith(".") or child.name == "__pycache__":
            continue
        skill = child / "SKILL.md"
        if not skill.is_file():
            raise SkillError("missing SKILL.md: %s" % skill)
        files.append(skill)
    if not files:
        raise SkillError("skills directory has no SKILL.md: %s" % directory)
    return files


def _triggers(value, path: Path) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise SkillError("invalid skill file %s: triggers must be a list" % path)
    if len(value) > MAX_TRIGGERS:
        raise SkillError("invalid skill file %s: too many triggers" % path)
    cleaned = []
    for item in value:
        if not isinstance(item, str):
            raise SkillError("invalid skill file %s: a trigger must be a string" % path)
        text = " ".join(item.split())
        if len(text) < 3 or len(text) > MAX_TRIGGER_CHARS:
            raise SkillError("invalid skill file %s: trigger length is invalid" % path)
        cleaned.append(text)
    return cleaned


def _tool(value, path: Path) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or value.strip() not in TOOL_NAMES:
        raise SkillError("invalid skill file %s: unknown tool" % path)
    return value.strip()


def _cap_body(body: str) -> tuple[str, bool]:
    if len(body) <= MAX_SKILL_BODY_CHARS:
        return body, False
    kept = body[:MAX_SKILL_BODY_CHARS].rstrip()
    return kept + "\n…", True


def _choose(user_text: str, index: list[SkillMeta]) -> SkillMeta | None:
    folded = " ".join((user_text or "").lower().split())
    if not folded:
        return None
    df = _description_doc_freq(index)
    ranked = []
    for meta in index:
        score = _score(folded, meta, doc_freq=df, index_size=len(index))
        if score == (0, 0, 0):
            continue
        ranked.append((score, meta))
    if not ranked:
        return None
    ranked.sort(key=lambda item: (-item[0][0], -item[0][1], -item[0][2], item[1].name))
    return ranked[0][1]

def _phrase_in_folded(needle: str, folded: str) -> bool:
    """True when needle appears as a whole-word/phrase span, not a substring."""
    if not needle:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])"
    return re.search(pattern, folded) is not None


def _description_doc_freq(index: list[SkillMeta]) -> dict[str, int]:
    """Document frequency of description content words across the skill index."""
    df: dict[str, int] = {}
    for meta in index:
        seen = set()
        for word in _WORD.findall((meta.description or "").lower()):
            if len(word) < 5 or word in _STOP or word in seen:
                continue
            seen.add(word)
            df[word] = df.get(word, 0) + 1
    return df


_GENERIC_DESC = frozenset({
    "model", "models", "modeling", "estimation", "estimate", "estimates",
    "estimated", "estimating", "learning", "system", "systems", "method",
    "methods", "based", "using", "digital", "data", "process", "processing",
    "general", "approach", "approaches", "technique", "techniques",
    "framework", "frameworks", "application", "applications", "analysis",
    "problem", "problems", "result", "results", "output", "outputs",
    "input", "inputs", "value", "values", "number", "numbers", "function",
    "functions", "algorithmic",
})


def _score(
    folded: str,
    meta: SkillMeta,
    *,
    doc_freq: dict[str, int] | None = None,
    index_size: int = 0,
) -> tuple[int, int, int]:
    trigger_len = 0
    for trigger in meta.triggers:
        needle = " ".join(trigger.lower().split())
        if len(needle) >= 3 and _phrase_in_folded(needle, folded):
            trigger_len = max(trigger_len, len(needle))
    name_phrase = meta.name.replace("-", " ")
    name_hit = 1 if name_phrase and _phrase_in_folded(name_phrase, folded) else 0
    user_tokens = set(_TOKEN.findall(folded))
    matched = []
    seen = set()
    for word in _WORD.findall(meta.description.lower()):
        if len(word) < 5 or word in _STOP:
            continue
        if word in user_tokens and word not in seen:
            seen.add(word)
            matched.append(word)
    if len(matched) < 2:
        description_score = 0
    else:
        score = 0
        specific = 0
        dfmap = doc_freq or {}
        n = max(1, int(index_size) or 1)
        for word in matched:
            df = int(dfmap.get(word, 1) or 1)
            if word in _GENERIC_DESC:
                score += 1
                continue
            idf = max(1.0, (n / df))
            weight = int(round(len(word) * min(idf, 8.0) / 2.0))
            if df <= max(2, n // 10):
                specific += 1
            score += max(1, weight)
        if specific == 0 and all(w in _GENERIC_DESC for w in matched):
            description_score = 0
        else:
            description_score = score
    return (trigger_len, description_score, name_hit)

