from datetime import datetime

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.enquiries.models import Enquiry, EnquiryStatus, ExperienceLevel


@pytest.fixture
async def clean_enquiries(db_session: AsyncSession):
    await db_session.execute(text("DELETE FROM enquiries"))
    await db_session.commit()
    yield
    await db_session.rollback()
    await db_session.execute(text("DELETE FROM enquiries"))
    await db_session.commit()


async def test_enquiry_persists_with_defaults(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    created_at = datetime(2026, 11, 28, 10, 30)
    enquiry = Enquiry(
        full_name="Asha Sharma",
        phone_number="+919876543210",
        age=18,
        experience_level=ExperienceLevel.BEGINNER,
        created_at=created_at,
        updated_at=created_at,
    )
    db_session.add(enquiry)
    await db_session.commit()

    result = await db_session.execute(select(Enquiry).where(Enquiry.id == enquiry.id))
    persisted = result.scalar_one()

    assert persisted.status is EnquiryStatus.NEW
    assert persisted.phone_number == "+919876543210"
    assert persisted.age == 18
    assert persisted.email is None
    assert persisted.created_at == created_at


@pytest.mark.parametrize(
    "field, value",
    [
        ("age", 5),
        ("phone_number", "+915123456789"),
    ],
)
async def test_enquiry_rejects_invalid_database_values(
    db_session: AsyncSession,
    clean_enquiries: None,
    field: str,
    value: object,
) -> None:
    values = {
        "full_name": "Invalid Record",
        "phone_number": "+919876543210",
        "created_at": datetime(2026, 11, 28, 10, 30),
        "updated_at": datetime(2026, 11, 28, 10, 30),
        field: value,
    }
    db_session.add(Enquiry(**values))

    with pytest.raises(DBAPIError):
        await db_session.commit()
    await db_session.rollback()


async def test_phone_number_is_not_unique(
    db_session: AsyncSession,
    clean_enquiries: None,
) -> None:
    timestamp = datetime(2026, 11, 28, 10, 30)
    db_session.add_all(
        [
            Enquiry(
                full_name="First Record",
                phone_number="+919876543210",
                created_at=timestamp,
                updated_at=timestamp,
            ),
            Enquiry(
                full_name="Second Record",
                phone_number="+919876543210",
                created_at=timestamp,
                updated_at=timestamp,
            ),
        ]
    )

    await db_session.commit()
    result = await db_session.execute(select(Enquiry))
    assert len(result.scalars().all()) == 2
