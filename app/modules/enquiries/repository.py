from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime

from sqlalchemy import asc, case, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.enquiries.models import Enquiry, EnquiryStatus, ExperienceLevel
from app.modules.enquiries.schemas import EnquiryListQuery


class EnquiryRepository:
    """Persistence operations for enquiry records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        full_name: str,
        phone_number: str,
        email: str | None,
        age: int | None,
        experience_level: ExperienceLevel | None,
        message: str | None,
        created_at: datetime,
        updated_at: datetime,
    ) -> Enquiry:
        enquiry = Enquiry(
            full_name=full_name,
            phone_number=phone_number,
            email=email,
            age=age,
            experience_level=experience_level,
            message=message,
            created_at=created_at,
            updated_at=updated_at,
        )
        self.session.add(enquiry)
        await self.session.flush()
        await self.session.refresh(enquiry)
        return enquiry

    async def get_by_id(self, enquiry_id: int) -> Enquiry | None:
        statement = select(Enquiry).where(Enquiry.id == enquiry_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def find_by_phone_number(self, phone_number: str) -> list[Enquiry]:
        statement = (
            select(Enquiry)
            .where(Enquiry.phone_number == phone_number)
            .order_by(desc(Enquiry.created_at), desc(Enquiry.id))
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def list(
        self,
        *,
        query: EnquiryListQuery,
    ) -> tuple[list[Enquiry], int]:
        predicates = self._build_predicates(query)
        count_statement = select(func.count()).select_from(Enquiry).where(*predicates)
        total = int((await self.session.execute(count_statement)).scalar_one())

        sort_column = {
            "CREATED_AT": Enquiry.created_at,
            "UPDATED_AT": Enquiry.updated_at,
            "NEXT_FOLLOW_UP_AT": Enquiry.next_follow_up_at,
        }[query.sort_by]
        order_expression = asc if query.order == "ASC" else desc
        ordering = self._follow_up_ordering(query, sort_column)
        ordering.extend((order_expression(sort_column), order_expression(Enquiry.id)))

        statement = (
            select(Enquiry)
            .where(*predicates)
            .order_by(*ordering)
            .offset(query.offset)
            .limit(query.limit)
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all()), total

    async def update(
        self,
        enquiry: Enquiry,
        *,
        values: Mapping[str, object],
        updated_at: datetime,
    ) -> Enquiry:
        for field, value in values.items():
            setattr(enquiry, field, value)
        enquiry.updated_at = updated_at
        await self.session.flush()
        return enquiry

    @staticmethod
    def _build_predicates(query: EnquiryListQuery) -> list[object]:
        predicates: list[object] = []
        if query.status is not None:
            predicates.append(Enquiry.status == EnquiryStatus(query.status))
        if query.experience_level is not None:
            predicates.append(
                Enquiry.experience_level == ExperienceLevel(query.experience_level)
            )
        if query.search is not None:
            search_pattern = f"%{query.search}%"
            predicates.append(
                or_(
                    Enquiry.full_name.ilike(search_pattern),
                    Enquiry.phone_number.ilike(search_pattern),
                    Enquiry.email.ilike(search_pattern),
                )
            )
        if query.created_from is not None:
            predicates.append(Enquiry.created_at >= query.created_from)
        if query.created_to is not None:
            predicates.append(Enquiry.created_at <= query.created_to)
        if query.next_follow_up_from is not None:
            predicates.append(Enquiry.next_follow_up_at >= query.next_follow_up_from)
        if query.next_follow_up_to is not None:
            predicates.append(Enquiry.next_follow_up_at <= query.next_follow_up_to)
        return predicates

    @staticmethod
    def _follow_up_ordering(
        query: EnquiryListQuery,
        sort_column: object,
    ) -> list[object]:
        if query.sort_by != "NEXT_FOLLOW_UP_AT":
            return []
        nulls_last = case((sort_column.is_(None), 1), else_=0)
        return [asc(nulls_last)]
