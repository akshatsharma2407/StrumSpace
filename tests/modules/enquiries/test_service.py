from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.modules.enquiries.models import EnquiryStatus
from app.modules.enquiries.service import EnquiryService
from app.modules.enquiries.schemas import EnquiryCreate, EnquiryInternalUpdate, EnquiryVisitorUpdate

IST = ZoneInfo("Asia/Kolkata")


async def test_service_creates_new_record_even_when_phone_matches(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    service = EnquiryService(db_session)
    existing = await service.create(
        EnquiryCreate(full_name="First", phone_number="9876543210")
    )

    created = await service.create(
        EnquiryCreate(full_name="Second", phone_number="+91 98765 43210")
    )

    matches = await service.get_by_phone_number("9876543210")
    assert len(matches) == 2
    assert created.id != existing.id
    assert created.status == EnquiryStatus.NEW
    assert created.phone_number == existing.phone_number
    assert created.created_at.tzinfo is None


async def test_get_by_id_raises_safe_not_found(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    with pytest.raises(AppException) as error:
        await EnquiryService(db_session).get_by_id(999999)

    assert error.value.code == "ENQUIRY_NOT_FOUND"
    assert error.value.status_code == 404


async def test_visitor_cannot_update_closed_enquiry(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    service = EnquiryService(db_session)
    enquiry = await service.create(EnquiryCreate(full_name="Closed", phone_number="9876543210"))
    await service.update_for_internal_team(
        enquiry.id,
        EnquiryInternalUpdate(status="CLOSED"),
    )

    with pytest.raises(AppException) as error:
        await service.update_for_visitor(enquiry.id, EnquiryVisitorUpdate(email="a@example.com"))

    assert error.value.code == "ENQUIRY_CLOSED"


async def test_internal_can_reopen_and_visitor_update_preserves_omitted_fields(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    service = EnquiryService(db_session)
    enquiry = await service.create(
        EnquiryCreate(full_name="Visitor", phone_number="9876543210", email="a@example.com")
    )
    await service.update_for_internal_team(
        enquiry.id,
        EnquiryInternalUpdate(status="CLOSED"),
    )
    reopened = await service.update_for_internal_team(
        enquiry.id,
        EnquiryInternalUpdate(status="INTERESTED"),
    )
    updated = await service.update_for_visitor(
        enquiry.id,
        EnquiryVisitorUpdate(email=None),
    )

    assert reopened.status == EnquiryStatus.INTERESTED
    assert updated.full_name == "Visitor"
    assert updated.email is None
    assert updated.updated_at >= enquiry.created_at
    assert datetime.now(IST).utcoffset() is not None


async def test_phone_lookup_rejects_invalid_number(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    with pytest.raises(ValueError, match="valid Indian mobile"):
        await EnquiryService(db_session).get_by_phone_number("12345")
