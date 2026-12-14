from httpx import AsyncClient

PROJECT = {"name": "Demo", "slug": "demo", "description": "Demo project"}


async def test_create_and_list_projects(client: AsyncClient) -> None:
    created = await client.post("/api/v1/projects", json=PROJECT)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["slug"] == "demo"
    assert body["name"] == "Demo"
    assert body["id"]

    listed = await client.get("/api/v1/projects")
    assert listed.status_code == 200
    assert [project["slug"] for project in listed.json()] == ["demo"]


async def test_duplicate_slug_conflicts(client: AsyncClient) -> None:
    first = await client.post("/api/v1/projects", json=PROJECT)
    assert first.status_code == 201
    second = await client.post("/api/v1/projects", json=PROJECT)
    assert second.status_code == 409


async def test_invalid_slug_is_rejected(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/projects",
        json={"name": "Bad", "slug": "Not Valid!"},
    )
    assert response.status_code == 422
