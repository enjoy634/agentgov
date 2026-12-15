from typing import Any

from agentgov.models import PolicyEffect, PolicyRule
from agentgov.policy.engine import evaluate_policy, extract_action_facts, path_matches_prefix


def _rule(
    rule_id: str,
    *,
    tool: str = "*",
    effect: str = "allow",
    priority: int = 0,
    conditions: dict[str, Any] | None = None,
    enabled: bool = True,
) -> PolicyRule:
    return PolicyRule(
        id=rule_id,
        project_id="project",
        name=rule_id,
        tool=tool,
        effect=effect,
        priority=priority,
        conditions=conditions or {},
        enabled=enabled,
    )


def test_no_rule_uses_default_effect() -> None:
    decision = evaluate_policy([], "terminal", {"command": "ls"})
    assert decision.effect == PolicyEffect.ALLOW
    assert decision.rule_id is None

    denied = evaluate_policy(
        [],
        "terminal",
        {"command": "ls"},
        default_effect=PolicyEffect.DENY,
    )
    assert denied.effect == PolicyEffect.DENY


def test_terminal_command_regex_and_rule_priority() -> None:
    rules = [
        _rule(
            "deny-rm",
            tool="terminal",
            effect="deny",
            priority=100,
            conditions={"command_regex": r"\brm\s+-rf\b"},
        ),
        _rule(
            "allow-pytest",
            tool="terminal",
            effect="allow",
            priority=10,
            conditions={"command_regex": r"^pytest\b"},
        ),
    ]
    denied = evaluate_policy(rules, "terminal", {"command": "rm -rf build"})
    assert denied.effect == PolicyEffect.DENY
    assert denied.rule_id == "deny-rm"

    allowed = evaluate_policy(rules, "terminal", {"command": "pytest -q"})
    assert allowed.effect == PolicyEffect.ALLOW
    assert allowed.rule_id == "allow-pytest"

    # No rule matches "echo", so the default applies.
    assert evaluate_policy(rules, "terminal", {"command": "echo ok"}).effect == PolicyEffect.ALLOW


def test_higher_priority_wins_over_specificity() -> None:
    rules = [
        _rule("specific-allow", tool="terminal", effect="allow", priority=50),
        _rule("generic-deny", tool="*", effect="deny", priority=10),
    ]
    assert evaluate_policy(rules, "terminal", {"command": "ls"}).rule_id == "specific-allow"


def test_stricter_effect_breaks_a_tie() -> None:
    rules = [
        _rule("allow", tool="terminal", effect="allow", priority=10),
        _rule("deny", tool="terminal", effect="deny", priority=10),
        _rule("approve", tool="terminal", effect="require_approval", priority=10),
    ]
    assert evaluate_policy(rules, "terminal", {"command": "ls"}).effect == PolicyEffect.DENY


def test_file_editor_path_and_operation_conditions() -> None:
    rules = [
        _rule(
            "deny-env",
            tool="file_editor",
            effect="deny",
            priority=100,
            conditions={"path_prefix": "/workspace/.env"},
        ),
        _rule(
            "allow-view",
            tool="file_editor",
            effect="allow",
            priority=20,
            conditions={"file_operation": "view"},
        ),
        _rule(
            "approve-edits",
            tool="file_editor",
            effect="require_approval",
            priority=10,
            conditions={"file_operation": "str_replace"},
        ),
    ]
    assert (
        evaluate_policy(
            rules, "file_editor", {"command": "create", "path": "/workspace/.env/prod"}
        ).effect
        == PolicyEffect.DENY
    )
    assert (
        evaluate_policy(
            rules, "file_editor", {"command": "view", "path": "/workspace/app.py"}
        ).rule_id
        == "allow-view"
    )
    assert (
        evaluate_policy(
            rules, "file_editor", {"command": "str_replace", "path": "/workspace/app.py"}
        ).effect
        == PolicyEffect.REQUIRE_APPROVAL
    )
    assert (
        evaluate_policy(
            rules, "file_editor", {"command": "create", "path": "/workspace/app.py"}
        ).effect
        == PolicyEffect.ALLOW
    )


def test_conditions_are_conjunctive_and_disabled_rules_are_ignored() -> None:
    rule = _rule(
        "env-only-writes",
        tool="file_editor",
        effect="deny",
        priority=100,
        conditions={"path_prefix": "/workspace/.env", "file_operation": "create"},
    )
    matching = evaluate_policy(
        [rule], "file_editor", {"command": "create", "path": "/workspace/.env"}
    )
    assert matching.effect == PolicyEffect.DENY
    assert (
        evaluate_policy(
            [rule], "file_editor", {"command": "view", "path": "/workspace/.env"}
        ).effect
        == PolicyEffect.ALLOW
    )
    disabled = _rule(
        "env-only-writes",
        tool="file_editor",
        effect="deny",
        priority=100,
        conditions={"path_prefix": "/workspace/.env", "file_operation": "create"},
        enabled=False,
    )
    assert (
        evaluate_policy(
            [disabled], "file_editor", {"command": "create", "path": "/workspace/.env"}
        ).effect
        == PolicyEffect.ALLOW
    )


def test_path_prefix_is_normalized_and_boundary_aware() -> None:
    assert path_matches_prefix("C:\\work\\.env\\prod", "c:/work/.env")
    assert path_matches_prefix("C:\\work\\.env\\prod", "C:\\work\\.env")
    assert path_matches_prefix("/workspace/.env", "/workspace/.env")
    assert not path_matches_prefix("/workspace/.env.local", "/workspace/.env")
    assert not path_matches_prefix("/workspace/.env.local", "/workspace/.env/")
    assert path_matches_prefix("/workspace/app.py", "/workspace")


def test_extract_action_facts() -> None:
    terminal = extract_action_facts("terminal", {"command": "pytest", "timeout": 5})
    assert terminal.shell_command == "pytest"
    assert terminal.path is None

    editor = extract_action_facts(
        "file_editor", {"command": "create", "path": "/tmp/a.txt", "file_text": "x"}
    )
    assert editor.file_operation == "create"
    assert editor.path == "/tmp/a.txt"
