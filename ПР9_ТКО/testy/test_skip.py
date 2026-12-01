"""Сценарий «Пропуск точки»: API, MongoDB и документ пропуска."""

import pytest
from pymongo import MongoClient

from conftest import TEST_MONGO_PORT


def skip_payload(**overrides):
    data = {
        "task_id": "T-245",
        "stop_seq": 2,
        "stops_total": 10,
        "container_id": "c11",
        "address": "ул. Аксакова, 7",
        "reason": "Контейнер отсутствует",
        "driver": "Петров А.С.",
        "vehicle": "Мусоровоз №1",
        "idempotency_key": "T-245:skip:2",
    }
    data.update(overrides)
    return data


async def test_create_skip_and_get(client):
    response = await client.post("/api/skips", json=skip_payload())
    assert response.status_code == 201
    created = response.json()

    assert created["skip_id"].startswith("S-")
    assert created["task_id"] == "T-245"
    assert created["stop_seq"] == 2
    assert created["address"] == "ул. Аксакова, 7"
    assert created["reason"] == "Контейнер отсутствует"
    assert created["status"] == "skipped"
    assert created["idempotency_key"] == "T-245:skip:2"

    response = await client.get(f"/api/skips/{created['skip_id']}")
    assert response.status_code == 200
    assert response.json() == created


async def test_list_skips_and_filter(client):
    first = await client.post("/api/skips", json=skip_payload(stop_seq=2))
    second = await client.post(
        "/api/skips",
        json=skip_payload(
            stop_seq=3,
            container_id="c03",
            address="ул. Шукина, 12",
            idempotency_key="T-999:skip:3",
            task_id="T-999",
        ),
    )
    assert first.status_code == 201
    assert second.status_code == 201

    response = await client.get("/api/skips", params={"task_id": "T-245"})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["skip_id"] == first.json()["skip_id"]

    response = await client.get("/api/skips")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_skip_idempotency_returns_existing(client):
    first = await client.post("/api/skips", json=skip_payload())
    second = await client.post("/api/skips", json=skip_payload())

    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["skip_id"] == second.json()["skip_id"]

    response = await client.get("/api/skips")
    assert len(response.json()) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"reason": "x"},
        {"stop_seq": 11},
        {"stops_total": 0},
        {"reason": ""},
    ],
)
async def test_skip_validation_returns_422(client, payload):
    response = await client.post("/api/skips", json=skip_payload(**payload))
    assert response.status_code == 422


async def test_get_unknown_skip_returns_404(client):
    response = await client.get("/api/skips/S-FFFFFFFF")
    assert response.status_code == 404


async def test_delete_skip_then_get_404(client):
    created = await client.post("/api/skips", json=skip_payload())
    skip_id = created.json()["skip_id"]

    response = await client.delete(f"/api/skips/{skip_id}")
    assert response.status_code == 200

    response = await client.get(f"/api/skips/{skip_id}")
    assert response.status_code == 404

    response = await client.delete(f"/api/skips/{skip_id}")
    assert response.status_code == 404


async def test_skip_document_matches_api_and_delete(client):
    created = await client.post("/api/skips", json=skip_payload())
    assert created.status_code == 201
    record = created.json()

    mongo = MongoClient(f"mongodb://127.0.0.1:{TEST_MONGO_PORT}")
    try:
        document = mongo["tko_test"]["skips"].find_one({"skip_id": record["skip_id"]})
        assert document is not None
        assert document["address"] == record["address"]
        assert document["reason"] == record["reason"]
        assert document["status"] == "skipped"

        response = await client.delete(f"/api/skips/{record['skip_id']}")
        assert response.status_code == 200
        assert mongo["tko_test"]["skips"].find_one({"skip_id": record["skip_id"]}) is None
    finally:
        mongo.close()
