from httpx import AsyncClient


async def test_audit_log_records_admin_and_policy_actions(client: AsyncClient) -> None:
    project_response = await client.post(
        "/api/v1/projects",
        json={"name": "Audit", "slug": "audit"},
    )
    assert project_response.status_code == 201
    project_id: str = project_response.json()["id"]

    key_response = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": "audit-key", "role": "viewer"},
    )
    assert key_response.status_code == 201
    key = key_response.json()

    rule_response = await client.post(
        f"/api/v1/projects/{project_id}/policy-rules",
        json={
            "name": "audit rule",
            "tool": "terminal",
            "effect": "deny",
            "conditions": {"command_regex": r"rm\s+-rf"},
        },
    )
    assert rule_response.status_code == 201
    rule_id = rule_response.json()["id"]

    quota_response = await client.patch(
        f"/api/v1/projects/{project_id}/quota",
        json={"max_sessions": 5},
    )
    assert quota_response.status_code == 200

    revoke_response = await client.delete(
        f"/api/v1/projects/{project_id}/api-keys/{key['id']}",
    )
    assert revoke_response.status_code == 200

    logs_response = await client.get(f"/api/v1/projects/{project_id}/audit-logs")
    assert logs_response.status_code == 200
    logs = logs_response.json()
    actions = {entry["action"] for entry in logs}
    assert {
        "project.create",
        "api_key.create",
        "api_key.revoke",
        "policy_rule.create",
        "quota.update",
    } <= actions
    policy_entry = next(entry for entry in logs if entry["action"] == "policy_rule.create")
    assert policy_entry["resource_id"] == rule_id
    assert policy_entry["resource_type"] == "policy_rule"
    assert policy_entry["details"]["effect"] == "deny"
    api_key_entry = next(entry for entry in logs if entry["action"] == "api_key.create")
    assert key["api_key"] not in str(api_key_entry)
    assert all(key["api_key"] not in str(entry) for entry in logs)


async def test_audit_logs_require_owner(client: AsyncClient) -> None:
    project_response = await client.post(
        "/api/v1/projects",
        json={"name": "Audit roles", "slug": "audit-roles"},
    )
    project_id: str = project_response.json()["id"]
    viewer_response = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": "viewer", "role": "viewer"},
    )
    viewer_headers = {
        "Authorization": f"Bearer {viewer_response.json()['api_key']}",
    }
    forbidden = await client.get(
        f"/api/v1/projects/{project_id}/audit-logs",
        headers=viewer_headers,
    )
    assert forbidden.status_code == 403
    member_response = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": "member", "role": "member"},
    )
    member_headers = {
        "Authorization": f"Bearer {member_response.json()['api_key']}",
    }
    member_forbidden = await client.get(
        f"/api/v1/projects/{project_id}/audit-logs",
        headers=member_headers,
    )
    assert member_forbidden.status_code == 403
