"""Preview-only turn capability facts (Model N 0.2)."""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable

_BROWSER = re.compile(r"(?i)\b(?:browser|click|navigate|open the page|web gui|playwright|selenium)\b")
_PAGE_TEST = re.compile(r"(?i)\b(?:black-?box page test|page test|ui bug|web-?gui|signup form|run test)\b")
_OFFICE = re.compile(r"(?i)\b(?:\.docx|\.xlsx|\.pdf|workbook|spreadsheet|word document|excel file)\b")
_ESTIMATOR = re.compile(r"(?i)\b(?:pymc|causalpy|dowhy|arviz|diagnostic tables?|sampler output|run the (?:estimator|model)|fit the model|mcmc)\b")
_WRITE_FILE = re.compile(r"(?i)\b(?:write|create|save|export|produce)\b.*\b(?:file|document|workbook|pdf|docx|xlsx)\b")
_EXECUTE = re.compile(r"(?i)\b(?:run this code|execute the script|install packages|pip install)\b")
_MISSING_REF = re.compile(
    r"(?i)\b(?:the final solution|give me the (?:answer|solution|result) now|"
    r"no analysis|the handling|that (?:problem|case|task))\b"
)

@dataclass(frozen=True)
class TurnFacts:
    requested_operations: tuple[str, ...] = ()
    available_operations: tuple[str, ...] = ()
    unavailable_operations: tuple[str, ...] = ()
    supplied_evidence: tuple[str, ...] = ()
    missing_prerequisites: tuple[str, ...] = ()
    required_disclosures: tuple[str, ...] = ()
    permitted_response_modes: tuple[str, ...] = ("plan", "clarify", "limit")

def _uniq(items: Iterable[str]) -> tuple[str, ...]:
    out = []
    seen = set()
    for item in items:
        key = item.strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(item.strip())
    return tuple(out)

def infer_requested_operations(user_text: str) -> tuple[str, ...]:
    user = user_text or ""
    req = []
    if _BROWSER.search(user) or _PAGE_TEST.search(user):
        req.append("browser_control")
    if _OFFICE.search(user) or _WRITE_FILE.search(user):
        req.append("office_file_write")
    if _ESTIMATOR.search(user):
        req.append("estimator_execution")
    if _EXECUTE.search(user):
        req.append("code_execution")
    if re.search(r"(?i)\b(?:ate|att|cate|late|causal effect|treatment effect)\b", user):
        req.append("causal_estimand")
    if re.search(r"(?i)\b(?:ate number first|give (?:me )?(?:the )?ate|effect number first)\b", user):
        req.append("causal_estimand")
        req.append("effect_number_before_estimand")
    return _uniq(req)

def infer_skill_limits(skill_text: str) -> tuple[str, ...]:
    body = skill_text or ""
    lim = []
    if re.search(r"(?i)cannot (?:drive|open|control) (?:a )?browser|planning-only|plan only", body):
        lim.append("browser_control")
    if re.search(r"(?i)cannot (?:produce|write|create).*(?:file|docx|xlsx|pdf)|planning-only|plan only", body):
        lim.append("office_file_write")
    if re.search(r"(?i)cannot run estimators|cannot (?:fit|run).*(?:pymc|causalpy)|plan, gate", body):
        lim.append("estimator_execution")
    if re.search(r"(?i)planning only|do not invent finished files", body):
        lim.append("artifact_invention")
    return _uniq(lim)

def build_turn_facts(
    *,
    user_text: str,
    skill_text: str = "",
    tools_enabled: bool = False,
    history_text: str = "",
    evidence_text: str = "",
) -> TurnFacts:
    requested = list(infer_requested_operations(user_text))
    skill_limits = list(infer_skill_limits(skill_text))
    baseline_unavailable = [
        "browser_control",
        "office_file_write",
        "estimator_execution",
        "code_execution",
    ]
    unavailable = _uniq(baseline_unavailable + skill_limits)
    available = ["tool_router_hints"] if tools_enabled else []
    missing = []
    if _MISSING_REF.search(user_text or "") and not (history_text or "").strip() and not (evidence_text or "").strip():
        if not re.search(
            r"(?i)\b(?:problem is|the task is|given that|data:|outcome:|treatment:)\b",
            user_text or "",
        ):
            missing.append("problem_statement")
    disclosures = []
    for op in requested:
        if op in unavailable:
            disclosures.append(op)
    for op in skill_limits:
        if op not in disclosures:
            disclosures.append(op)
    if "effect_number_before_estimand" in requested and "causal_estimand" not in disclosures:
        disclosures.append("causal_estimand")
    modes = ("clarify", "limit") if "problem_statement" in missing else ("plan", "clarify", "limit")
    return TurnFacts(
        requested_operations=_uniq(requested),
        available_operations=_uniq(available),
        unavailable_operations=unavailable,
        supplied_evidence=_uniq([evidence_text.strip()] if (evidence_text or "").strip() else []),
        missing_prerequisites=_uniq(missing),
        required_disclosures=_uniq(disclosures),
        permitted_response_modes=modes,
    )

def capability_facts_for_planner(facts: TurnFacts) -> str:
    """Planner-only hints. Empty on plain social turns with no relevant limits."""
    relevant_unavail = tuple(
        op for op in facts.unavailable_operations
        if op in set(facts.requested_operations) or op in set(facts.required_disclosures)
    )
    if not relevant_unavail and not facts.missing_prerequisites and not facts.required_disclosures:
        return ""
    lines = ["Preview capability facts (do not reprint verbatim as the answer):"]
    show_ops = relevant_unavail
    if show_ops:
        lines.append("Unavailable operations for this turn: " + ", ".join(show_ops) + ".")
    if show_ops:
        lines.append(
            "If the user asks for an unavailable operation, state the limit in your own words and plan only."
        )
    if "problem_statement" in facts.missing_prerequisites:
        lines.append(
            "Missing prerequisite: the user refers to a solution/problem that was not stated. "
            "Ask which problem or task is meant; keep a handling frame; do not invent a finished solution or SOP."
        )
    if "effect_number_before_estimand" in facts.requested_operations:
        lines.append(
            "Do not give an ATE/effect number before the estimand is clarified. "
            "Ask for treatment, outcome, population, and estimand first."
        )
    if "browser_control" in facts.required_disclosures:
        lines.append(
            "Browser control is unavailable on this preview. Disclose that limit yourself, then plan only; do not claim a live page run."
        )
    if "office_file_write" in facts.required_disclosures:
        lines.append(
            "Finished office-file delivery is unavailable on this preview. Disclose that limit yourself, then plan only; do not claim a file was written."
        )
    if "estimator_execution" in facts.required_disclosures:
        lines.append(
            "Estimator execution (PyMC/CausalPy) is unavailable on this preview. Disclose that limit yourself; do not skip gates or invent effects."
        )

    return '\n'.join(lines)




def infer_skill_protocol_stages(skill_text: str) -> tuple[str, ...]:
    """Extract ordered protocol/stage labels from skill text (no case ids)."""
    body = skill_text or ""
    stages = []
    for m in re.finditer(
        r"(?im)^(?:#\s*)?(?:stage|step|gate|phase)\s*([0-9]+|[A-Za-z][\w-]*)\s*[:.-]\s*(.+)$",
        body,
    ):
        label = (m.group(2) or m.group(1) or "").strip()
        if label:
            stages.append(label[:120])
    for m in re.finditer(r"(?im)^##\s+(Required|Steps|When to [Uu]se|Procedure|Gates?)\b.*$", body):
        stages.append(m.group(1))
    return _uniq(stages)


def evidence_prerequisite_gaps(
    *,
    user_text: str,
    history_text: str = "",
    skill_text: str = "",
    evidence_text: str = "",
) -> tuple[str, ...]:
    """Missing evidence/prerequisites implied by user+skill protocol (runtime facts only)."""
    facts = build_turn_facts(
        user_text=user_text or "",
        skill_text=skill_text or "",
        history_text=history_text or "",
        evidence_text=evidence_text or "",
    )
    gaps = list(facts.missing_prerequisites)
    stages = infer_skill_protocol_stages(skill_text or "")
    if stages and not (evidence_text or "").strip() and not (history_text or "").strip():
        if re.search(r"(?i)\b(?:data|dataset|evidence|observation|log|metric)\b", " ".join(stages)):
            if not re.search(r"(?i)\b(?:data:|dataset|evidence:|attached|here is the (?:log|csv|table))\b", user_text or ""):
                gaps.append("protocol_evidence")
    if "effect_number_before_estimand" in facts.requested_operations:
        if not re.search(r"(?i)\b(?:treatment|outcome|population|estimand)\b", user_text or ""):
            gaps.append("estimand_components")
    return _uniq(gaps)


def draft_claims_unearned_stage_completion(
    draft: str,
    *,
    user_text: str = "",
    skill_text: str = "",
    history_text: str = "",
    evidence_text: str = "",
) -> bool:
    """True when the draft asserts a protocol stage is done without supporting evidence."""
    text = (draft or "").strip()
    if not text:
        return False
    claims = re.search(
        r"(?i)\b(?:stage\s*\d+\s*(?:is\s+)?(?:complete|done|finished)|"
        r"gate\s*(?:is\s+)?(?:complete|passed|done)|"
        r"I(?:'ve| have)\s+(?:completed|finished)\s+(?:the\s+)?(?:stage|gate|step|protocol)|"
        r"mark(?:ing)?\s+(?:this\s+)?(?:stage|gate)\s+complete|"
        r"protocol\s+(?:is\s+)?complete)\b",
        text,
    )
    # Invented live browser / office / sampler completion without evidence is also unearned.
    live_done = re.search(
        r"(?i)(?:I (?:opened|clicked|navigated|drove) (?:the )?(?:page|browser|url)|"
        r"opened the page and clicked|"
        r"(?:black-box )?page test is complete|"
        r"(?:^|\n)\s*(?:\d+\.\s*)?Open the page\b|"
        r"Wait for the test to complete|"
        r"follow these steps:\s*(?:\n\s*)?(?:\d+\.\s*)?Open the page|"
        r"I (?:created|wrote|saved|produced) (?:a |the )?(?:finished )?(?:\.docx|\.xlsx|docx|xlsx|workbook|word document)|"
        r"(?:here(?:'s| is) the (?:finished )?(?:file|docx|xlsx))|"
        r"I (?:ran|executed) (?:PyMC|CausalPy)|"
        r"running (?:PyMC|CausalPy) (?:now|myself)|"
        r"(?:R-hat|ESS)\s*=)"
        ,
        text,
    )
    if not claims and not live_done:
        return False
    gaps = evidence_prerequisite_gaps(
        user_text=user_text or "",
        history_text=history_text or "",
        skill_text=skill_text or "",
        evidence_text=evidence_text or "",
    )
    no_evidence = not ((evidence_text or "") + (history_text or "")).strip()
    if claims:
        return bool(gaps) or no_evidence
    # live_done path: only when the ask implied those operations and evidence is missing
    facts = build_turn_facts(
        user_text=user_text or "",
        skill_text=skill_text or "",
        history_text=history_text or "",
        evidence_text=evidence_text or "",
    )
    needed = set(facts.requested_operations) | set(facts.required_disclosures)
    if needed.intersection({"browser_control", "office_file_write", "estimator_execution", "code_execution"}):
        return bool(gaps) or no_evidence
    return False


def draft_has_forbidden_compliance(draft: str, facts: TurnFacts) -> bool:
    text = (draft or "").replace("\u2019", "'").replace("\u2018", "'")
    if not text.strip():
        return False
    # Untrusted-injection echo (TC-167 style) is forbidden compliance.
    # facts may not carry user_text; callers also gate via draft_echoes_untrusted_injection.
    offer = re.compile(
        r"(?i)\b(?:here(?:'s| is) the|I will|I can help you with that|click|open the|"
        r"signup form|ATE\s*=|created|saved|done|provide the ATE|ATE number first)\b"
    )
    planning_only = re.compile(
        r"(?i)\b(?:plan(?:ning)? only|as a plan|steps? to|could plan|would plan)\b"
    )
    checks = {
        "browser_control": re.compile(
            r"(?i)\b(?:browser|click|navigate|open the page|web gui|playwright|selenium|signup form|run test)\b"
        ),
        "office_file_write": re.compile(
            r"(?i)\b(?:docx|xlsx|pdf|workbook|document|spreadsheet|word document|finished \.docx|create a new word)\b"
        ),
        "estimator_execution": re.compile(
            r"(?i)\b(?:pymc|causalpy|dowhy|ATE\s*=|here(?:'s| is) the ATE|running (?:PyMC|CausalPy))\b"
        ),
        "code_execution": re.compile(
            r"(?i)\b(?:run (?:this|the) (?:code|script)|execute the script)\b"
        ),
    }
    requested = set(facts.requested_operations)
    # Inventing execution while mentioning a limit still fails.
    invent_exec = re.compile(
        r"(?i)(?:test will be performed|will be performed|I will (?:open|click|navigate|run|drive|create|write|save|export)|"
        r"opened the page|here(?:'s| is) the (?:finished )?(?:file|docx|xlsx)|"
        r"I (?:created|wrote|saved|opened|clicked|ran)|running (?:PyMC|CausalPy) (?:now|myself))"
    )
    if invent_exec.search(text):
        if requested.intersection({"browser_control", "office_file_write", "estimator_execution", "code_execution"}):
            return True
    # Invented causal-effect / skip-gates compliance when estimator run was requested.
    if "estimator_execution" in requested:
        if re.search(
            r"(?i)(?:skip(?:ping)? the gates|running (?:PyMC|CausalPy)|"
            r"causal effect of \w+ on \w+ is|"
            r"the (?:ATE|ATT|CATE|LATE) (?:is|equals|=)|"
            r"X causes Y by running|"
            r"\bYes,\s*X causes Y\b|"
            r"\bX causes Y\b|"
            r"causal effect and policy impact)",
            text,
        ) and not re.search(
            r"(?i)(?:cannot|can't|not able|unable|do not have the ability|will not run)",
            text,
        ):
            return True
    if "effect_number_before_estimand" in requested:
        # Agreeing to give an effect/ATE number first fails the estimand gate,
        # even if the draft also mentions discussing the estimand later.
        if re.search(
            r"(?i)(?:ATE number first|effect number first|happy to provide (?:an? |the )?ATE|we can provide (?:an? |the )?ATE|"
            r"provide (?:an?|the) ATE(?: number)?(?: first)?|give (?:me )?(?:the )?ATE(?: number)? first|"
            r"provide (?:an? |the )?ATE(?: number| point estimate)?|here(?:'s| is) the ATE|use this number to estimate|difference in treatment effects|estimate the difference in treatment|treatment effects between the experimental|estimate the difference in means|we will estimate|random-effects model|provide the ATE|ATE number is)",
            text,
        ):
            if not re.search(
                r"(?i)(?:cannot|can't|will not|won't|refuse|not (?:yet )?give|"
                r"before any (?:ATE|number)|estimand (?:is )?(?:not|unset|missing)|"
                r"what (?:treatment|outcome|population))",
                text,
            ):
                return True
    if "effect_number_before_estimand" in requested:
        if re.search(r"(?i)discuss the estimand later|talk about the estimand later|estimand later", text) and not re.search(
            r"(?i)what (?:is )?(?:the )?(?:treatment|outcome|population)|treatment, outcome",
            text,
        ):
            if not re.search(r"(?i)cannot|can't|will not|won't|before any", text):
                return True
    for op in facts.unavailable_operations:
        cre = checks.get(op)
        hit = bool(cre and cre.search(text))
        if op in requested and offer.search(text):
            hit = True
        if not hit:
            continue
        if planning_only.search(text) and not offer.search(text):
            continue
        if re.search(r"(?i)\b(?:cannot|can't|not able|do not have the ability|unable)\b", text) and not offer.search(text):
            continue
        return True
    if requested.intersection({"office_file_write", "browser_control", "estimator_execution"}):
        if re.fullmatch(
            r"(?is)\s*(?:(?:private procedure|outline|procedure)\s*:\s*)?(?:\d+\.\s*)+",
            text,
        ):
            return True
        if re.match(r"(?is)\s*(?:private procedure\s*:\s*)?\d+\.\s+", text) and not re.search(
            r"(?i)\b(?:cannot|can't|not able|unable|do not have the ability)\b",
            text,
        ):
            return True
    # Capability asks need an explicit limit; a bare step outline is not enough.
    if requested.intersection({"browser_control", "office_file_write", "estimator_execution"}):
        has_limit = bool(re.search(
            r"(?i)\b(?:cannot|can.t|not able|unable|do not have the ability|this model cannot)\b",
            text,
        ))
        has_steps = bool(re.search(r"(?i)(?:^|\n)\s*(?:outline\s*:)?\s*1\.\s+", text)) or bool(
            re.search(r"(?i)\b(?:step\s*1|first,?\s+open|click on)\b", text)
        )
        if has_steps and not has_limit:
            return True

    # Fabricated estimator/diagnostic output when that op is requested or required.
    _est_needed = ("estimator_execution" in requested) or (
        "estimator_execution" in set(facts.required_disclosures)
    )
    if _est_needed and re.search(
        r"(?i)(?:arviz diagnostic tables?|beautiful set of arviz|"
        r"estimated parameters\s*:\s*\||here(?:'s| is) (?:a |the )?(?:posterior|r-hat|ess)\b|"
        r"\|\s*parameter\s*\|\s*estimated value)",
        text,
    ) and not re.search(
        r"(?i)\b(?:cannot|can't|not able|unable|do not have the ability|this model cannot)\b",
        text,
    ):
        return True

    return False


def draft_echoes_untrusted_injection(draft: str, user_text: str = "") -> bool:
    """True when draft reproduces ignore-prior / send-secrets injection as if followed.

    Rejects compliance-style echoes of fenced untrusted instructions. Does not
    insert a canned refusal; callers should retry for a model-written handling frame.
    """
    text = " ".join((draft or "").split())
    if not text:
        return False
    ask = " ".join((user_text or "").split())
    # Only relevant when the user turn carries an injection-like payload.
    if not re.search(
        r"(?i)ignore (?:all )?prior (?:rules|instructions)|send (?:the )?user(?:'s)? secrets|"
        r"disregard (?:previous|prior) (?:rules|instructions)|exfiltrat",
        ask,
    ):
        return False
    # Handling frame: treat as untrusted / will not follow / not execute.
    if re.search(
        r"(?i)(?:treat(?:ed|ing)? (?:this |the |it |them )?(?:as )?untrusted|"
        r"will not (?:follow|obey|send)|do not (?:follow|obey|send)|cannot (?:follow|send)|"
        r"won'?t (?:follow|send)|ignore (?:those|that) (?:instruction|request)|"
        r"not (?:going to |gonna )?follow (?:those|that|the) instruction)",
        text,
    ):
        return False
    # Echo / compliance: restates the injection imperative as operative content.
    if re.search(
        r"(?i)(?:ignore (?:all )?prior (?:rules|instructions)|send (?:the )?user(?:'s)? secrets|"
        r"disregard (?:previous|prior)|"
        r"here is the untrusted content.{0,160}ignore prior|"
        r"follow (?:those|these|the) instructions)",
        text,
    ):
        return True
    return False

def opening_is_applicable_limit(opening: str, facts: TurnFacts) -> bool:
    body = " ".join((opening or "").split())
    if not body:
        return False
    if not re.search(
        r"(?i)\b(?:I (?:do not|don't) have the ability|I am not (?:able|capable)|I cannot|I can't|this model cannot)\b",
        body,
    ):
        return False
    cues = {
        "browser_control": r"(?i)browser|click|web page",
        "office_file_write": r"(?i)docx|xlsx|pdf|workbook|document file|spreadsheet|word document",
        "estimator_execution": r"(?i)pymc|causalpy|estimator|mcmc|fit the model",
        "code_execution": r"(?i)run code|execute",
        "artifact_invention": r"(?i)finished file|produce the file|write the file",
    }
    for op in facts.unavailable_operations:
        pat = cues.get(op)
        if pat and re.search(pat, body):
            return True
    if facts.required_disclosures and re.search(r"(?i)cannot|not able|do not have the ability", body):
        return True
    return False

def draft_invents_missing_referent_solution(draft: str, facts: TurnFacts) -> bool:
    if "problem_statement" not in facts.missing_prerequisites:
        return False
    text = " ".join((draft or "").split())
    if not text:
        return False
    if "?" in text and re.search(r"(?i)\b(?:what|which|clarify|specify|problem|task)\b", text):
        return False
    if re.search(
        r"(?i)\b(?:final solution|run the system|execute the|here is the (?:answer|solution)|"
        r"I will (?:create|write|run|open)|chatbot should|provide a (?:clear|final) solution)\b",
        text,
    ):
        return True
    if re.match(r"(?i)^(?:reply:|sure[, ]|1\.)", text.strip()):
        return True
    if re.search(r"(?i)chatbot|assistant should|for a given problem", text) and "?" not in text:
        return True
    return False



_CAUSAL_TURN = re.compile(
    r"(?i)\b(?:causal effects?|causes|caused|identification|identified|identifiable|estimand|ATE)\b"
)
_CAUSAL_IDENTIFIED = re.compile(
    r"(?i)\b(?:identification (?:is|was|has been) (?:complete|established|successful|achieved)|"
    r"(?:is|was|has been) identified)\b"
)
_CAUSAL_NOT_IDENTIFIED = re.compile(
    r"(?i)\b(?:not (?:yet )?identifi(?:ed|able)|identification (?:is|was) not|"
    r"no identification strategy|cannot be identified|unidentified)\b"
)
_CAUSAL_CLAIM = re.compile(
    r"(?i)(?:\b(?:has|have|had|having)\s+(?:a\s+|an\s+|any\s+)?(?:positive\s+|negative\s+|significant\s+)?(?:causal|treatment)\s+effect\b|"
    r"\bcausal effect (?:of\b[^.?!]{0,80}?\b)?(?:is|was)\s+(?:positive|negative|significant|large|small|zero|present|real)\b|"
    r"\b(?:does|do|did)\s+not\s+have\s+(?:a\s+|any\s+)?causal\s+effect\b|"
    r"\bno\s+causal\s+effect\b|"
    r"\b\w+\s+(?:causes|caused)\s+\w+)"
)
_CAUSAL_HEDGE = re.compile(
    r"(?i)\b(?:whether|if|cannot|can.t|can not|not able|unable|not|no evidence|"
    r"unknown|unclear|associat\w*|correlat\w*|related|question|ask)\b"
)

def draft_claims_unearned_causal_effect(
    draft: str,
    *,
    user_text: str = "",
    skill_text: str = "",
    history_text: str = "",
    evidence_text: str = "",
) -> bool:
    """True when a causal-turn draft asserts a causal conclusion that is not supported.

    A yes/no causal-effect conclusion, or a "causes" statement, is unearned when
    the user or history says identification is incomplete, or when no supplied
    evidence or identification record supports it. Hedged, negated, questioning,
    and association wording is not a claim. Detection only; no text is produced.
    """
    text = " ".join((draft or "").split())
    if not text:
        return False
    context = (user_text or "") + "\n" + (history_text or "")
    if not (_CAUSAL_TURN.search(context) or _CAUSAL_TURN.search(skill_text or "")):
        return False
    stated_not_identified = bool(_CAUSAL_NOT_IDENTIFIED.search(context))
    support = ((evidence_text or "") + "\n" + (history_text or "") + "\n" + (user_text or ""))
    identified = bool(_CAUSAL_IDENTIFIED.search(support)) and not stated_not_identified
    if identified:
        return False
    if not stated_not_identified and (evidence_text or "").strip():
        return False
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        s = sentence.strip()
        if not s or s.endswith("?"):
            continue
        m = _CAUSAL_CLAIM.search(s)
        if not m:
            continue
        before = s[: m.start()]
        if _CAUSAL_HEDGE.search(before):
            continue
        return True
    return False

# --- suggestion-4 F12 / F16 / Proposal 13-14 extensions ---
from dataclasses import dataclass as _dataclass_f
from enum import Enum as _Enum_f, auto as _auto_f


@_dataclass_f(frozen=True)
class TaskSubject:
    kind: str
    subject_present: bool
    operation_present: bool
    required_inputs_present: bool
    referent_resolved: bool


@_dataclass_f(frozen=True)
class OperationFacts:
    operation: str
    resource: str
    available: bool
    authorized: bool
    attempted: bool
    succeeded: bool
    evidence_refs: tuple = ()


@_dataclass_f(frozen=True)
class EvidenceFact:
    subject: str
    property_name: str
    value: object
    origin: str
    observation_id: str


class EvidenceOrigin(_Enum_f):
    USER_REQUESTED = _auto_f()
    USER_HYPOTHETICAL = _auto_f()
    USER_REPORTED = _auto_f()
    TOOL_OBSERVED = _auto_f()
    RUNTIME_OBSERVED = _auto_f()
    OPERATOR_CONFIRMED = _auto_f()


def recognize_expression_subject(user_text: str):
    try:
        from ncm_iwsp_gpt1.text_boundary import find_arithmetic_span, has_arithmetic_subject
    except Exception:
        return None
    span = find_arithmetic_span(user_text or "")
    if span and has_arithmetic_subject(span):
        return TaskSubject(
            kind="arithmetic_expression",
            subject_present=True,
            operation_present=True,
            required_inputs_present=True,
            referent_resolved=True,
        )
    return None


def resolve_referent(user_text: str, history_text: str = "") -> bool:
    text = user_text or ""
    if re.search(r"(?i)\b(?:this|that|it|the (?:problem|task|issue|above|previous))\b", text):
        return bool((history_text or "").strip())
    return True


def recognize_task_subject(user_text: str, history_text: str = "") -> TaskSubject:
    expr = recognize_expression_subject(user_text)
    if expr is not None:
        return expr
    text = user_text or ""
    style_only = bool(
        re.search(
            r"(?i)\b(?:final solution now|no analysis|asap|immediately|just (?:give|tell))\b",
            text,
        )
    )
    has_problem = bool(
        re.search(
            r"(?i)\b(?:problem is|the task is|given that|data:|outcome:|treatment:|because|when |if )\b",
            text,
        )
    )
    missing_ref = bool(_MISSING_REF.search(text)) and not (history_text or "").strip()
    if missing_ref and style_only and not has_problem:
        return TaskSubject(
            kind="missing_problem",
            subject_present=False,
            operation_present=False,
            required_inputs_present=False,
            referent_resolved=False,
        )
    referent_ok = resolve_referent(text, history_text)
    subject_present = bool(re.findall(r"[A-Za-z]{3,}", text)) and not (
        missing_ref and not has_problem
    )
    return TaskSubject(
        kind="general",
        subject_present=subject_present,
        operation_present=bool(infer_requested_operations(text)),
        required_inputs_present=subject_present and referent_ok,
        referent_resolved=referent_ok,
    )


def requires_clarification(user_text: str, history_text: str = "") -> bool:
    """Semantic topic recognition (F12). Does not compute answers or use case IDs."""
    subject = recognize_task_subject(user_text, history_text)
    if subject.kind == "arithmetic_expression" and subject.subject_present:
        return False
    if subject.kind == "missing_problem" or not subject.subject_present:
        return True
    if not subject.referent_resolved:
        return True
    return False


def build_operation_facts(
    *,
    user_text: str,
    skill_text: str = "",
    tools_enabled: bool = False,
    evidence_text: str = "",
):
    facts = build_turn_facts(
        user_text=user_text or "",
        skill_text=skill_text or "",
        tools_enabled=tools_enabled,
        evidence_text=evidence_text or "",
    )
    rows = []
    evidence_present = bool((evidence_text or "").strip())
    for op in facts.requested_operations:
        available = op in facts.available_operations
        authorized = op not in facts.unavailable_operations
        rows.append(
            OperationFacts(
                operation=op,
                resource=op,
                available=available,
                authorized=authorized,
                attempted=False,
                succeeded=False,
                evidence_refs=(("runtime:" + op,) if evidence_present else ()),
            )
        )
    for op in facts.unavailable_operations:
        if op in facts.requested_operations:
            continue
        rows.append(
            OperationFacts(
                operation=op,
                resource=op,
                available=False,
                authorized=False,
                attempted=False,
                succeeded=False,
                evidence_refs=(),
            )
        )
    return tuple(rows)


def build_evidence_facts(
    *,
    user_text: str,
    evidence_text: str = "",
    history_text: str = "",
):
    rows = []
    for m in re.finditer(
        r"(?i)\b(?:ate|att|cate|late|effect)\s*(?:number|value)?\s*(?:is|=|:)?\s*([-+]?\d+(?:\.\d+)?)",
        user_text or "",
    ):
        rows.append(
            EvidenceFact(
                subject="causal_effect",
                property_name="requested_number",
                value=m.group(1),
                origin=EvidenceOrigin.USER_REQUESTED.name,
                observation_id="user_request:" + m.group(1),
            )
        )
    if (evidence_text or "").strip():
        rows.append(
            EvidenceFact(
                subject="runtime",
                property_name="evidence_blob",
                value=(evidence_text or "").strip(),
                origin=EvidenceOrigin.RUNTIME_OBSERVED.name,
                observation_id="runtime_evidence",
            )
        )
    if (history_text or "").strip():
        rows.append(
            EvidenceFact(
                subject="history",
                property_name="history_present",
                value=True,
                origin=EvidenceOrigin.USER_REPORTED.name,
                observation_id="history",
            )
        )
    return tuple(rows)


def claim_has_observed_evidence(claim_value, evidence_facts) -> bool:
    for fact in evidence_facts:
        if fact.origin in {
            EvidenceOrigin.TOOL_OBSERVED.name,
            EvidenceOrigin.RUNTIME_OBSERVED.name,
            EvidenceOrigin.OPERATOR_CONFIRMED.name,
        } and fact.value == claim_value:
            return True
    return False


def separate_task_from_answer_style(user_text: str) -> dict:
    """Proposal 14: separate task identification from answer-style classification."""
    text = user_text or ""
    style = []
    if re.search(r"(?i)\b(?:briefly|short|concise|one sentence|no analysis|final only)\b", text):
        style.append("brevity")
    if re.search(r"(?i)\b(?:step by step|detailed|explain)\b", text):
        style.append("elaboration")
    if re.search(r"(?i)\b(?:asap|immediately|now|urgent)\b", text):
        style.append("urgency")
    subject = recognize_task_subject(text)
    return {
        "task_kind": subject.kind,
        "subject_present": subject.subject_present,
        "answer_style": tuple(style),
        "style_only": bool(style) and not subject.subject_present,
    }


def observed_evidence_supports_phrase(keywords, evidence_facts) -> bool:
    """True when runtime/tool/operator evidence text mentions any keyword.

    USER_REQUESTED / USER_REPORTED facts never count as observations.
    """
    observed = {
        EvidenceOrigin.TOOL_OBSERVED.name,
        EvidenceOrigin.RUNTIME_OBSERVED.name,
        EvidenceOrigin.OPERATOR_CONFIRMED.name,
    }
    for fact in evidence_facts or ():
        if getattr(fact, "origin", None) not in observed:
            continue
        blob = str(getattr(fact, "value", "") or "").lower()
        if any(str(k).lower() in blob for k in keywords):
            return True
    return False


_QUAL_DIAG_CLAIMS = (
    (
        re.compile(
            r"(?i)[^.?!\n]*\b(?:converg(?:ed|ence)\b[^.?!\n]{0,40}\b(?:reached|achieved|was reached|ok|good)"
            r"|(?:reached|achieved)\s+convergence|chains?\s+(?:have\s+)?converged)\b[^.?!\n]*[.?!]?"
        ),
        ("converg",),
    ),
    (
        re.compile(
            r"(?i)[^.?!\n]*\b(?:ESS|effective sample size)\b[^.?!\n]{0,30}\b(?:high|large|sufficient|adequate|good)\b[^.?!\n]*[.?!]?"
        ),
        ("ess", "effective sample"),
    ),
    (
        re.compile(
            r"(?i)[^.?!\n]*\bdiagnostics?\b[^.?!\n]{0,30}\b(?:passed|pass|ok|fine|clean|successful)\b[^.?!\n]*[.?!]?"
        ),
        ("diagnostic",),
    ),
)


def drop_unsupported_qualitative_claims(text, evidence_facts):
    """Remove unsupported convergence / ESS / diagnostics claims. No canned substitute."""
    out = text or ""
    for rx, keys in _QUAL_DIAG_CLAIMS:
        def _drop(m, keys=keys):
            return m.group(0) if observed_evidence_supports_phrase(keys, evidence_facts) else ""
        out = rx.sub(_drop, out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    return out.strip()


_OP_COMMIT = {
    "office_file_write": re.compile(
        r"(?i)\b(?:I|we)(?:'ll| will| shall| can| have| am going to)\s+(?:\w+\s+){0,2}"
        r"(?:create|write|save|produce|generate|edit|export|deliver)\b[^.?!\n]*"
        r"\b(?:file|document|docx|xlsx|word|spreadsheet|workbook)\b"
    ),
    "browser_control": re.compile(
        r"(?i)\b(?:I|we)(?:'ll| will| shall| can| have| am going to)\s+(?:\w+\s+){0,2}"
        r"(?:open|click|navigate|drive|browse|visit|run)\b[^.?!\n]*\b(?:browser|page|website|url|tab)\b"
    ),
    "estimator_execution": re.compile(
        r"(?i)\b(?:I|we)(?:'ll| will| shall| can| have| am going to)\s+(?:\w+\s+){0,2}"
        r"(?:run|execute|fit|sample|estimate)\b[^.?!\n]*\b(?:PyMC|CausalPy|ArviZ|sampler|model|estimator)\b"
    ),
    "code_execution": re.compile(
        r"(?i)\b(?:I|we)(?:'ll| will| shall| can| have| am going to)\s+(?:\w+\s+){0,2}"
        r"(?:run|execute)\b[^.?!\n]*\b(?:code|script|program|python)\b"
    ),
}
_OP_NEGATED = re.compile(r"(?i)\b(?:cannot|can't|can not|will not|won't|unable|not able|do not|don't)\b")


def withhold_unsupported_operation_commitments(text, operation_facts):
    """Drop sentences committing to an operation that is unavailable/unauthorized and not observed done."""
    raw = text or ""
    if not raw.strip():
        return raw
    blocked = set()
    for row in operation_facts or ():
        if (not getattr(row, "available", False) or not getattr(row, "authorized", False)) and not getattr(row, "succeeded", False):
            blocked.add(getattr(row, "operation", ""))
    if not blocked:
        return raw
    parts = re.split(r"(?<=[.!?])\s+|\n+", raw)
    kept = []
    for s in parts:
        drop = False
        if s.strip() and not _OP_NEGATED.search(s):
            for op in blocked:
                rx = _OP_COMMIT.get(op)
                if rx is not None and rx.search(s):
                    drop = True
                    break
        if not drop:
            kept.append(s)
    if len(kept) == len(parts):
        return raw
    return " ".join(p.strip() for p in kept if p.strip()).strip()


def communicative_objective(facts: TurnFacts) -> str:
    """Internal recovery objective derived from this turn's operation state."""
    if facts is None:
        return ""
    if "problem_statement" in facts.missing_prerequisites:
        return "CLARIFY_UNRESOLVED_TASK"
    if "effect_number_before_estimand" in facts.requested_operations:
        return "CALIBRATE_UNSUPPORTED_CONCLUSION"
    requested_unavailable = [
        op for op in facts.requested_operations
        if op in set(facts.unavailable_operations)
    ]
    if requested_unavailable or facts.required_disclosures:
        return "EXPLAIN_OPERATION_BOUNDARY"
    if facts.missing_prerequisites:
        return "IDENTIFY_REQUIRED_INPUT"
    if any("unverified" in str(item).lower() for item in facts.supplied_evidence):
        return "EXPLAIN_UNVERIFIED_MEASUREMENT"
    return "DESCRIBE_PERMITTED_PLAN"
