from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.dependencies import get_db_session
from app.main import app


@pytest.fixture
async def enquiry_api_client(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> AsyncIterator[AsyncClient]:
    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db_session] = override_session
    try:
        yield async_client
    finally:
        app.dependency_overrides.pop(get_db_session, None)


@pytest.mark.anyio
async def test_enquiry_create_retrieve_and_visitor_update(
    enquiry_api_client: AsyncClient,
    clean_enquiries: None,
) -> None:
    created = await enquiry_api_client.post(
        "/api/v1/enquiries",
        json={"full_name": "  Ravi Kumar ", "phone_number": "9876543210"},
    )
    assert created.status_code == 201
    payload = created.json()
    assert payload["full_name"] == "Ravi Kumar"
    assert payload["phone_number"] == "+919876543210"
    assert payload["status"] == "NEW"
    assert "next_follow_up_at" not in payload

    enquiry_id = payload["id"]
    retrieved = await enquiry_api_client.get(f"/api/v1/enquiries/{enquiry_id}")
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == enquiry_id

    updated = await enquiry_api_client.patch(
        f"/api/v1/enquiries/{enquiry_id}",
        json={"email": "ravi@example.com"},
    )
    assert updated.status_code == 200
    assert updated.json()["email"] == "ravi@example.com"
    assert "next_follow_up_at" not in updated.json()


@pytest.mark.anyio
async def test_internal_routes_manage_follow_up_and_status(
    enquiry_api_client: AsyncClient,
    clean_enquiries: None,
) -> None:
    created = await enquiry_api_client.post(
        "/api/v1/enquiries",
        json={"full_name": "Ravi Kumar", "phone_number": "9876543210"},
    )
    enquiry_id = created.json()["id"]

    updated = await enquiry_api_client.patch(
        f"/api/v1/internal/enquiries/{enquiry_id}",
        json={
            "status": "CLOSED",
            "next_follow_up_at": "2027-01-01T10:00:00+05:30",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "CLOSED"
    assert updated.json()["next_follow_up_at"] == "2027-01-01T10:00:00+05:30"

    visitor_update = await enquiry_api_client.patch(
        f"/api/v1/enquiries/{enquiry_id}",
        json={"message": "Update"},
    )
    assert visitor_update.status_code == 409
    assert visitor_update.json()["error"]["code"] == "ENQUIRY_CLOSED"


@pytest.mark.anyio
async def test_enquiry_list_filters_and_paginates(
    enquiry_api_client: AsyncClient,
    clean_enquiries: None,
) -> None:
    for name, phone in (("Ravi Kumar", "9876543210"), ("Asha Kumar", "9876543211")):
        response = await enquiry_api_client.post(
            "/api/v1/enquiries",
            json={"full_name": name, "phone_number": phone},
        )
        assert response.status_code == 201

    response = await enquiry_api_client.get(
        "/api/v1/internal/enquiries",
        params={"search": "Ravi", "limit": 1, "offset": 0},
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["limit"] == 1
    assert len(response.json()["items"]) == 1
    assert "last_contacted_at" in response.json()["items"][0]


@pytest.mark.anyio
async def test_enquiry_routes_return_standardized_validation_and_not_found_errors(
    enquiry_api_client: AsyncClient,
    clean_enquiries: None,
) -> None:
    invalid = await enquiry_api_client.post(
        "/api/v1/enquiries",
        json={"full_name": "", "phone_number": "123"},
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"

    missing = await enquiry_api_client.get("/api/v1/enquiries/999999")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "ENQUIRY_NOT_FOUND"
