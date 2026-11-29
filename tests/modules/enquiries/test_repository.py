from datetime import datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.enquiries.models import EnquiryStatus, ExperienceLevel
from app.modules.enquiries.repository import EnquiryRepository
from app.modules.enquiries.schemas import EnquiryListQuery


async def add_enquiry(
    repository: EnquiryRepository,
    *,
    name: str,
    phone: str,
    created_at: datetime,
    updated_at: datetime | None = None,
    email: str | None = None,
    status: EnquiryStatus = EnquiryStatus.NEW,
    experience_level: ExperienceLevel | None = None,
    next_follow_up_at: datetime | None = None,
):
    enquiry = await repository.create(
        full_name=name,
        phone_number=phone,
        email=email,
        age=None,
        experience_level=experience_level,
        message=None,
        created_at=created_at,
        updated_at=updated_at or created_at,
    )
    enquiry.status = status
    enquiry.next_follow_up_at = next_follow_up_at
    await repository.session.flush()
    return enquiry


async def test_create_get_and_update_do_not_commit(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    repository = EnquiryRepository(db_session)
    created_at = datetime(2026, 11, 28, 10, 30)

    enquiry = await repository.create(
        full_name="Asha Sharma",
        phone_number="+919876543210",
        email="asha@example.com",
        age=18,
        experience_level=ExperienceLevel.BEGINNER,
        message="Interested in weekend classes",
        created_at=created_at,
        updated_at=created_at,
    )
    assert enquiry.id is not None

    loaded = await repository.get_by_id(enquiry.id)
    assert loaded is enquiry
    assert loaded is not None
    assert loaded.full_name == "Asha Sharma"

    updated_at = datetime(2026, 11, 28, 11, 30)
    await repository.update(
        loaded,
        values={"full_name": "Asha Sharma Rao", "email": None},
        updated_at=updated_at,
    )
    assert loaded.full_name == "Asha Sharma Rao"
    assert loaded.email is None
    assert loaded.updated_at == updated_at

    await db_session.rollback()
    assert await repository.get_by_id(enquiry.id) is None


async def test_get_by_id_returns_none_for_missing_record(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    repository = EnquiryRepository(db_session)
    assert await repository.get_by_id(999999) is None


async def test_find_by_phone_returns_all_matches_in_deterministic_order(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    repository = EnquiryRepository(db_session)
    first_time = datetime(2026, 11, 28, 10, 30)
    second_time = datetime(2026, 11, 29, 10, 30)
    first = await add_enquiry(
        repository,
        name="First",
        phone="+919876543210",
        created_at=first_time,
    )
    second = await add_enquiry(
        repository,
        name="Second",
        phone="+919876543210",
        created_at=second_time,
    )
    await add_enquiry(
        repository,
        name="Other",
        phone="+916543210987",
        created_at=second_time,
    )

    matches = await repository.find_by_phone_number("+919876543210")
    assert [item.id for item in matches] == [second.id, first.id]


async def test_list_applies_filters_search_sort_pagination_and_exact_total(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    repository = EnquiryRepository(db_session)
    created_at = datetime(2026, 11, 28, 10, 30)
    await add_enquiry(
        repository,
        name="Asha Sharma",
        phone="+919876543210",
        email="asha@example.com",
        created_at=created_at,
        status=EnquiryStatus.INTERESTED,
        experience_level=ExperienceLevel.BEGINNER,
        next_follow_up_at=datetime(2026, 12, 1, 10, 30),
    )
    await add_enquiry(
        repository,
        name="Ravi Kumar",
        phone="+916543210987",
        email="ravi@example.com",
        created_at=datetime(2026, 11, 29, 10, 30),
        status=EnquiryStatus.NEW,
        experience_level=ExperienceLevel.ADVANCED,
    )
    await add_enquiry(
        repository,
        name="Asha Verma",
        phone="+919111111111",
        email="verma@example.com",
        created_at=datetime(2026, 11, 30, 10, 30),
        status=EnquiryStatus.INTERESTED,
        experience_level=ExperienceLevel.BEGINNER,
        next_follow_up_at=datetime(2026, 12, 2, 10, 30),
    )

    query = EnquiryListQuery(
        status="INTERESTED",
        experience_level="BEGINNER",
        search="asha",
        sort_by="CREATED_AT",
        order="DESC",
        limit=1,
        offset=1,
    )
    items, total = await repository.list(query=query)

    assert total == 2
    assert len(items) == 1
    assert items[0].full_name == "Asha Sharma"


async def test_list_places_null_follow_up_dates_last(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    repository = EnquiryRepository(db_session)
    scheduled = await add_enquiry(
        repository,
        name="Scheduled",
        phone="+919876543210",
        created_at=datetime(2026, 11, 28, 10, 30),
        next_follow_up_at=datetime(2026, 12, 1, 10, 30),
    )
    unscheduled = await add_enquiry(
        repository,
        name="Unscheduled",
        phone="+916543210987",
        created_at=datetime(2026, 11, 29, 10, 30),
    )

    query = EnquiryListQuery(sort_by="NEXT_FOLLOW_UP_AT", order="ASC")
    items, total = await repository.list(query=query)

    assert total == 2
    assert [item.id for item in items] == [scheduled.id, unscheduled.id]
