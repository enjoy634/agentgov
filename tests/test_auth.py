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


async def _create_key(
    client: AsyncClient,
    project_id: str,
    *,
    role: str,
    name: str = "test key",
) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": name, "role": role},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_project_management_requires_admin_key(
    anonymous_client: AsyncClient,
) -> None:
    create = await anonymous_client.post(
        "/api/v1/projects",
        json={"name": "No Auth", "slug": "no-auth"},
    )
    assert create.status_code == 401
    assert create.headers.get("www-authenticate") == "Bearer"

    listing = await anonymous_client.get("/api/v1/projects")
    assert listing.status_code == 401

    invalid = await anonymous_client.get(
        "/api/v1/projects",
        headers={"Authorization": "Bearer not-a-real-key"},
    )
    assert invalid.status_code == 401


async def test_api_key_lifecycle_and_roles(client: AsyncClient) -> None:
    project = await _create_project(client, "alpha")
    other = await _create_project(client, "beta")
    project_id = project["id"]
    other_id = other["id"]

    viewer_key = await _create_key(client, project_id, role="viewer", name="viewer")
    member_key = await _create_key(client, project_id, role="member", name="member")
    owner_key = await _create_key(client, project_id, role="owner", name="owner")
    viewer_headers = {"Authorization": f"Bearer {viewer_key['api_key']}"}
    member_headers = {"Authorization": f"Bearer {member_key['api_key']}"}
    owner_headers = {"Authorization": f"Bearer {owner_key['api_key']}"}

    listed = await client.get(f"/api/v1/projects/{project_id}/api-keys")
    assert listed.status_code == 200
    listed_keys = listed.json()
    assert {key["name"] for key in listed_keys} == {"viewer", "member", "owner"}
    assert all("api_key" not in key and "key_hash" not in key for key in listed_keys)

    # Viewer can read but cannot mutate.
    list_sessions = await client.get(
        f"/api/v1/projects/{project_id}/sessions",
        headers=viewer_headers,
    )
    assert list_sessions.status_code == 200
    viewer_create = await client.post(
        f"/api/v1/projects/{project_id}/sessions",
        json={"title": "viewer attempt"},
        headers=viewer_headers,
    )
    assert viewer_create.status_code == 403

    # Member can mutate the project's sessions but cannot touch another project or
    # manage keys.
    member_session = await client.post(
        f"/api/v1/projects/{project_id}/sessions",
        json={"title": "member session"},
        headers=member_headers,
    )
    assert member_session.status_code == 201
    member_other = await client.get(
        f"/api/v1/projects/{other_id}/sessions",
        headers=member_headers,
    )
    assert member_other.status_code == 403
    member_keys = await client.get(
        f"/api/v1/projects/{project_id}/api-keys",
        headers=member_headers,
    )
    assert member_keys.status_code == 403

    # Owner keys can manage keys; project keys cannot manage projects.
    owner_create = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": "owner-created", "role": "viewer"},
        headers=owner_headers,
    )
    assert owner_create.status_code == 201
    member_project_admin = await client.post(
        "/api/v1/projects",
        json={"name": "No Admin", "slug": "no-admin"},
        headers=member_headers,
    )
    assert member_project_admin.status_code == 403

    admin_as_any_project = await client.get(
        f"/api/v1/projects/{other_id}/sessions",
    )
    assert admin_as_any_project.status_code == 200

    # Revoking a key takes effect immediately.
    revoked = await client.delete(
        f"/api/v1/projects/{project_id}/api-keys/{member_key['id']}",
    )
    assert revoked.status_code == 200
    assert revoked.json()["revoked_at"] is not None
    after_revoke = await client.get(
        f"/api/v1/projects/{project_id}/sessions",
        headers=member_headers,
    )
    assert after_revoke.status_code == 401
