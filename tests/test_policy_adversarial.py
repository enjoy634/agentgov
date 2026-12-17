from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from pydantic import ValidationError

from agentgov.models import PolicyEffect, PolicyRule
from agentgov.policy.engine import evaluate_policy, path_matches_prefix
from agentgov.repositories.approvals import create_approval
from agentgov.schemas import PolicyRuleCreate


def _rule(
    rule_id: str,
    *,
    tool: str = "terminal",
    effect: str = "deny",
    priority: int = 0,
    conditions: dict[str, Any] | None = None,
) -> PolicyRule:
    return PolicyRule(
        id=rule_id,
        project_id="project",
        name=rule_id,
        tool=tool,
        effect=effect,
        priority=priority,
        conditions=conditions or {},
        enabled=True,
    )


def test_robust_command_rules_catch_chaining_case_and_newline_variants() -> None:
    rules = [
        _rule(
            "deny-curl",
            priority=100,
            conditions={"command_regex": r"(?i)\bcurl\b"},
        ),
        _rule(
            "deny-rm",
            priority=100,
            conditions={"command_regex": r"(?i)\brm\s+-rf\b"},
        ),
    ]
    evasion_attempts = [
        "curl https://example.com",
        "echo ok && CURL https://example.com",
        "sh -c 'echo hi; curl -s https://example.com'",
        "echo first\ncurl https://example.com",
        r"pytest && rm -rf build",
        "python -c 'run()' ; RM -RF ./tmp",
    ]
    for command in evasion_attempts:
        decision = evaluate_policy(rules, "terminal", {"command": command})
        assert decision.effect == PolicyEffect.DENY, command

    assert evaluate_policy(rules, "terminal", {"command": "pytest -q"}).effect == PolicyEffect.ALLOW


def test_anchored_rule_does_not_parse_shell_syntax_or_whitespace() -> None:
    """The engine is syntactic: policy authors must account for shell forms.

    This test documents the limitation rather than claiming shell-parser semantics. Rules
    should use unanchored tokens or explicit inline flags such as ``(?i)`` / ``(?m)``.
    """
    rules = [_rule("naive-curl", conditions={"command_regex": r"^curl\b"})]
    assert evaluate_policy(rules, "terminal", {"command": "curl x"}).effect == PolicyEffect.DENY
    assert evaluate_policy(rules, "terminal", {"command": "  curl x"}).effect == PolicyEffect.ALLOW
    assert (
        evaluate_policy(rules, "terminal", {"command": "echo ok && curl x"}).effect
        == PolicyEffect.ALLOW
    )


def test_priority_and_stricter_effect_inside_chained_command() -> None:
    rules = [
        _rule(
            "allow-pytest",
            effect="allow",
            priority=10,
            conditions={"command_regex": r"^pytest\b"},
        ),
        _rule(
            "deny-destructive",
            effect="deny",
            priority=10,
            conditions={"command_regex": r"(?i)\brm\s+-rf\b"},
        ),
    ]
    decision = evaluate_policy(
        rules,
        "terminal",
        {"command": "pytest -q && rm -rf /tmp/x"},
    )
    assert decision.effect == PolicyEffect.DENY
    assert decision.rule_id == "deny-destructive"


def test_path_traversal_does_not_match_an_allowed_prefix_and_falls_closed() -> None:
    rules = [
        _rule(
            "allow-src",
            tool="file_editor",
            effect="allow",
            priority=10,
            conditions={"path_prefix": "/workspace/src"},
        )
    ]
    for path in (
        "/workspace/src/../secrets.txt",
        "/workspace/src/./../../etc/passwd",
        "C:\\workspace\\src\\..\\secrets.txt",
        "/workspace/src2/file.txt",
    ):
        decision = evaluate_policy(
            rules,
            "file_editor",
            {"command": "view", "path": path},
            default_effect=PolicyEffect.DENY,
        )
        assert decision.effect == PolicyEffect.DENY, path
    allowed = evaluate_policy(
        rules,
        "file_editor",
        {"command": "view", "path": "/workspace/src/app.py"},
        default_effect=PolicyEffect.DENY,
    )
    assert allowed.effect == PolicyEffect.ALLOW


def test_windows_path_prefix_case_normalization_cannot_be_evaded_by_case() -> None:
    assert path_matches_prefix("C:\\WORKSPACE\\.ENV\\prod", "c:/workspace/.env")
    assert not path_matches_prefix("C:\\WORKSPACE\\.ENV.local", "C:\\work\\.env")
    assert not path_matches_prefix("C:\\workspace\\.env\\..\\secrets", "C:\\workspace\\.env")


def test_unknown_condition_keys_and_invalid_regex_are_rejected() -> None:
    with pytest.raises(ValidationError):
        PolicyRuleCreate.model_validate(
            {
                "name": "bad",
                "tool": "terminal",
                "effect": "deny",
                "conditions": {"command_regex": "(", "unknown": "x"},
            }
        )
    with pytest.raises(ValidationError):
        PolicyRuleCreate.model_validate(
            {
                "name": "bad",
                "tool": "terminal",
                "effect": "deny",
                "conditions": {"command_regex": "("},
            }
        )


async def test_approval_cross_project_access_is_rejected(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    project_a = (
        await client.post("/api/v1/projects", json={"name": "Adversarial A", "slug": "adv-a"})
    ).json()
    project_b = (
        await client.post("/api/v1/projects", json={"name": "Adversarial B", "slug": "adv-b"})
    ).json()
    session_a = (
        await client.post(
            f"/api/v1/projects/{project_a['id']}/sessions",
            json={"title": "Approval owner"},
        )
    ).json()

    async with app.state.session_factory() as db:
        approval = await create_approval(
            db,
            project_id=project_a["id"],
            session_id=session_a["id"],
            actions=[{"tool_name": "terminal", "action": {"command": "echo ok"}}],
            reason="Policy requires approval.",
        )
        await db.commit()
        approval_id = approval.id

    cross_get = await client.get(f"/api/v1/projects/{project_b['id']}/approvals/{approval_id}")
    assert cross_get.status_code == 404
    cross_approve = await client.post(
        f"/api/v1/projects/{project_b['id']}/approvals/{approval_id}/approve"
    )
    assert cross_approve.status_code == 404

    still_pending = await client.get(f"/api/v1/projects/{project_a['id']}/approvals/{approval_id}")
    assert still_pending.status_code == 200
    assert still_pending.json()["status"] == "pending"
