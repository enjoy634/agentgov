from typing import Any

from httpx import AsyncClient


async def _create_project(client: AsyncClient, slug: str) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/projects",
        json={"name": slug.title(), "slug": slug},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def _create_key(client: AsyncClient, project_id: str, role: str) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": f"test-{role}", "role": role},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_policy_rule_crud_and_validation(client: AsyncClient) -> None:
    project = await _create_project(client, "policy")
    project_id = project["id"]
    payload = {
        "name": "deny rm",
        "tool": "terminal",
        "effect": "deny",
        "priority": 100,
        "conditions": {"command_regex": r"rm\s+-rf"},
    }
    created = await client.post(f"/api/v1/projects/{project_id}/policy-rules", json=payload)
    assert created.status_code == 201, created.text
    rule = created.json()
    assert rule["effect"] == "deny"
    assert rule["conditions"] == {"command_regex": r"rm\s+-rf"}

    listed = await client.get(f"/api/v1/projects/{project_id}/policy-rules")
    assert listed.status_code == 200
    assert [row["name"] for row in listed.json()] == ["deny rm"]

    patched = await client.patch(
        f"/api/v1/projects/{project_id}/policy-rules/{rule['id']}",
        json={"enabled": False, "priority": 5},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["enabled"] is False
    assert patched.json()["priority"] == 5

    invalid_regex = await client.post(
        f"/api/v1/projects/{project_id}/policy-rules",
        json={**payload, "name": "bad regex", "conditions": {"command_regex": "("}},
    )
    assert invalid_regex.status_code == 422

    unknown_condition = await client.post(
        f"/api/v1/projects/{project_id}/policy-rules",
        json={**payload, "name": "unknown condition", "conditions": {"missing": "x"}},
    )
    assert unknown_condition.status_code == 422

    duplicate = await client.post(
        f"/api/v1/projects/{project_id}/policy-rules",
        json=payload,
    )
    assert duplicate.status_code == 409

    deleted = await client.delete(f"/api/v1/projects/{project_id}/policy-rules/{rule['id']}")
    assert deleted.status_code == 204
    after = await client.get(f"/api/v1/projects/{project_id}/policy-rules")
    assert after.json() == []


async def test_policy_rule_permissions_and_project_scope(client: AsyncClient) -> None:
    project = await _create_project(client, "policy-a")
    other = await _create_project(client, "policy-b")
    project_id = project["id"]
    viewer = await _create_key(client, project_id, "viewer")
    member = await _create_key(client, project_id, "member")
    owner = await _create_key(client, project_id, "owner")
    viewer_headers = {"Authorization": f"Bearer {viewer['api_key']}"}
    member_headers = {"Authorization": f"Bearer {member['api_key']}"}
    owner_headers = {"Authorization": f"Bearer {owner['api_key']}"}

    create_payload = {
        "name": "allow ls",
        "tool": "terminal",
        "effect": "allow",
        "priority": 1,
        "conditions": {"command_regex": r"^ls\b"},
    }
    viewer_create = await client.post(
        f"/api/v1/projects/{project_id}/policy-rules",
        json=create_payload,
        headers=viewer_headers,
    )
    assert viewer_create.status_code == 403
    member_create = await client.post(
        f"/api/v1/projects/{project_id}/policy-rules",
        json=create_payload,
        headers=member_headers,
    )
    assert member_create.status_code == 403

    owner_create = await client.post(
        f"/api/v1/projects/{project_id}/policy-rules",
        json=create_payload,
        headers=owner_headers,
    )
    assert owner_create.status_code == 201

    viewer_list = await client.get(
        f"/api/v1/projects/{project_id}/policy-rules",
        headers=viewer_headers,
    )
    assert viewer_list.status_code == 200
    assert len(viewer_list.json()) == 1

    cross_project = await client.get(
        f"/api/v1/projects/{other['id']}/policy-rules",
        headers=viewer_headers,
    )
    assert cross_project.status_code == 403
