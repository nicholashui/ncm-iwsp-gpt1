"""Decode-side Agent Skills for the Model N 0.2 preview.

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


def select_and_load(user_text: str, directory, *, selected_by: str = "") -> LoadedSkill | None:
    """Load the one matching SKILL.md, or None when nothing matches.

    Frontmatter is scanned for every skill. The body reader runs only for
    the winner.
    """
    if directory is None or str(directory).strip() == "":
        raise SkillError(
            "skills directory is not set. Pass --skills-dir or set skills.directory in the config."
        )
    index = index_skills(directory)
    chosen = _choose(user_text, index)
    if chosen is None:
        return None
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


def read_skill_frontmatter(path, *, library: Path | None = None) -> SkillMeta:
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
    ranked = []
    for meta in index:
        score = _score(folded, meta)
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


def _score(folded: str, meta: SkillMeta) -> tuple[int, int, int]:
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
        # Exact token match only: avoids "expert" inside "non-expert".
        # Unique words only: a repeated description token must not count twice.
        if word in user_tokens and word not in seen:
            seen.add(word)
            matched.append(word)
    # Description-only hits need two distinct content tokens so generic
    # overlap ("question"+"answer", a repeated "digital") does not load
    # unrelated algorithm skills.
    description_score = sum(len(word) for word in matched) if len(matched) >= 2 else 0
    return (trigger_len, description_score, name_hit)
