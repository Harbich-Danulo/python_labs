"""API integration tests covering health, OpenAPI docs, CRUD, rankings, and async httpx."""

from typing import Any

from fastapi.testclient import TestClient
from httpx import AsyncClient

from sport_results.external_api import fetch_many_rankings_concurrent


def test_health_and_root_endpoints(client: TestClient) -> None:
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert root_res.json()["health"] == "/health"

    health_res = client.get("/health")
    assert health_res.status_code == 200
    payload = health_res.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "ok"
    assert payload["environment"] in {"development", "test", "production"}
    assert payload["version"] == "1.0.0"


def test_openapi_and_docs_available(client: TestClient) -> None:
    schema_res = client.get("/openapi.json")
    assert schema_res.status_code == 200
    paths = schema_res.json()["paths"]
    for expected in ["/health", "/athletes", "/sports", "/results", "/sports/{sport_id}/ranking"]:
        assert expected in paths

    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200


def test_sport_athlete_result_crud_and_ranking(
    client: TestClient, seed_data: dict[str, Any]
) -> None:
    sprint_id = seed_data["sports"][0].id
    athlete_id = seed_data["athletes"][0].id

    # Create result
    res_create = client.post(
        "/results",
        json={
            "athlete_id": athlete_id,
            "sport_id": sprint_id,
            "score": 10.10,
            "category": "Фінал",
            "competition_name": "Чемпіонат",
        },
    )
    assert res_create.status_code == 201
    created_id = res_create.json()["id"]

    # List results
    res_list = client.get("/results")
    assert res_list.status_code == 200
    assert any(item["id"] == created_id for item in res_list.json())

    # Ranking check (lower is better for Біг на 100м)
    rank_res = client.get(f"/sports/{sprint_id}/ranking")
    assert rank_res.status_code == 200
    rank_data = rank_res.json()
    assert rank_data["best_score"] == 10.10
    assert rank_data["ranking"][0]["rank"] == 1

    # Statistics check
    stats_res = client.get(f"/sports/{sprint_id}/statistics")
    assert stats_res.status_code == 200
    assert stats_res.json()["total_results"] == 3

    # Update & delete
    patch_res = client.patch(f"/results/{created_id}", json={"score": 10.05})
    assert patch_res.status_code == 200
    assert patch_res.json()["score"] == 10.05

    assert client.delete(f"/results/{created_id}").status_code == 204
    assert client.get(f"/results/{created_id}").status_code == 404


def test_athlete_and_sport_error_codes(client: TestClient) -> None:
    payload = {"name": "Стрибки у висоту", "unit": "м", "is_lower_better": False}
    res = client.post("/sports", json=payload)
    assert res.status_code == 201
    dup = client.post("/sports", json=payload)
    assert dup.status_code == 409

    bad_athlete = client.post("/athletes", json={"name": "Малий", "country": "Україна", "age": 2})
    assert bad_athlete.status_code == 422

    missing = client.get("/athletes/99999")
    assert missing.status_code == 404


async def test_async_batch_and_concurrent_fetch(
    async_client: AsyncClient, seed_data: dict[str, Any]
) -> None:
    s1_id = seed_data["sports"][0].id
    s2_id = seed_data["sports"][1].id

    batch_res = await async_client.post(
        "/sports/rankings/batch",
        json={"sport_ids": [s1_id, s2_id, 99999]},
    )
    assert batch_res.status_code == 200
    batch_json = batch_res.json()
    assert batch_json["total_requested"] == 3
    assert batch_json["successful"] == 2

    concurrent = await fetch_many_rankings_concurrent(
        base_url="http://test",
        sport_ids=[s1_id, s2_id],
        max_concurrency=2,
        client=async_client,
    )
    assert len(concurrent) == 2
    assert concurrent[0]["sport_id"] == s1_id
