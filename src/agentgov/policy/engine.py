from __future__ import annotations

import posixpath
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from agentgov.models import PolicyEffect, PolicyRule

_EFFECT_RANK: dict[PolicyEffect, int] = {
    PolicyEffect.ALLOW: 0,
    PolicyEffect.REQUIRE_APPROVAL: 1,
    PolicyEffect.DENY: 2,
}


@dataclass(frozen=True, slots=True)
class ActionFacts:
    """Structured fields extracted from a tool action for policy matching."""

    tool_name: str
    shell_command: str | None = None
    path: str | None = None
    file_operation: str | None = None


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    effect: PolicyEffect
    rule_id: str | None = None
    rule_name: str | None = None
    reason: str = ""


def extract_action_facts(tool_name: str, action: Mapping[str, Any]) -> ActionFacts:
    """Extract the fields our rules understand from an action's argument dict.

    ``terminal`` actions carry a shell ``command``; ``file_editor`` actions carry a
    ``command`` (view/create/str_replace/insert/undo_edit) plus a ``path``.
    """
    if tool_name == "terminal":
        command = action.get("command")
        return ActionFacts(
            tool_name=tool_name,
            shell_command=command if isinstance(command, str) else None,
        )
    if tool_name == "file_editor":
        path = action.get("path")
        operation = action.get("command")
        return ActionFacts(
            tool_name=tool_name,
            path=path if isinstance(path, str) else None,
            file_operation=operation if isinstance(operation, str) else None,
        )
    path = action.get("path")
    return ActionFacts(tool_name=tool_name, path=path if isinstance(path, str) else None)


def _normalize_path(value: str) -> str:
    normalized = value.replace("\\", "/")
    if normalized.startswith("./"):
        normalized = normalized[2:]
    return posixpath.normpath(normalized)


def _looks_windows_style(value: str) -> bool:
    return "\\" in value or (len(value) >= 2 and value[1] == ":")


def path_matches_prefix(path: str, prefix: str) -> bool:
    """Return True when ``path`` is ``prefix`` itself or inside it."""
    if not prefix:
        return True
    normalized_path = _normalize_path(path)
    normalized_prefix = _normalize_path(prefix)
    if _looks_windows_style(path) or _looks_windows_style(prefix):
        # Windows paths are case-insensitive; normalize both sides before comparing.
        normalized_path = normalized_path.casefold()
        normalized_prefix = normalized_prefix.casefold()
    return normalized_path == normalized_prefix or normalized_path.startswith(
        normalized_prefix.rstrip("/") + "/"
    )


def _conditions_match(conditions: Mapping[str, Any], facts: ActionFacts) -> bool:
    command_regex = conditions.get("command_regex")
    if command_regex is not None:
        if facts.shell_command is None:
            return False
        if re.search(str(command_regex), facts.shell_command) is None:
            return False
    path_prefix = conditions.get("path_prefix")
    if path_prefix is not None and (
        facts.path is None or not path_matches_prefix(facts.path, str(path_prefix))
    ):
        return False
    file_operation = conditions.get("file_operation")
    return file_operation is None or facts.file_operation == str(file_operation)


def _precedence_key(rule: PolicyRule) -> tuple[int, int, int, int, str]:
    return (
        -rule.priority,
        -(1 if rule.tool != "*" else 0),
        -len(rule.conditions or {}),
        -_EFFECT_RANK.get(PolicyEffect(rule.effect), 0),
        rule.id or "",
    )


def evaluate_policy(
    rules: Sequence[PolicyRule],
    tool_name: str,
    action: Mapping[str, Any],
    *,
    default_effect: PolicyEffect = PolicyEffect.ALLOW,
) -> PolicyDecision:
    """Evaluate deterministic rules and return the winning decision.

    Precedence (highest first): priority, exact tool over ``*``, more conditions,
    stricter effect (deny > require_approval > allow), then rule id for stability.
    If no rule matches, ``default_effect`` is returned.
    """
    facts = extract_action_facts(tool_name, action)
    matching: list[PolicyRule] = []
    for rule in rules:
        if not rule.enabled:
            continue
        if rule.tool not in (tool_name, "*"):
            continue
        if not _conditions_match(rule.conditions or {}, facts):
            continue
        matching.append(rule)

    if not matching:
        return PolicyDecision(effect=default_effect, reason="no matching policy rule")

    winner = min(matching, key=_precedence_key)
    return PolicyDecision(
        effect=PolicyEffect(winner.effect),
        rule_id=winner.id,
        rule_name=winner.name,
        reason=(f"matched rule '{winner.name}' (priority {winner.priority}, tool {winner.tool})"),
    )
