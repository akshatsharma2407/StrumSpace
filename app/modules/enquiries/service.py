from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import re

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.modules.enquiries.models import Enquiry, EnquiryStatus
from app.modules.enquiries.repository import EnquiryRepository
from app.modules.enquiries.schemas import (
    EnquiryCreate,
    EnquiryInternalUpdate,
    EnquiryListQuery,
    EnquiryVisitorUpdate,
)

IST = ZoneInfo("Asia/Kolkata")
_PHONE_PATTERN = re.compile(r"^(?:\+91)?([6-9][0-9]{9})$")


def _normalize_phone_number(phone_number: str) -> str:
    compact = re.sub(r"\s+", "", phone_number.strip())
    match = _PHONE_PATTERN.fullmatch(compact)
    if match is None:
        raise ValueError("Enter a valid Indian mobile number")
    return f"+91{match.group(1)}"


class EnquiryService:
    """Business workflows for enquiry records."""

    def __init__(self, session: AsyncSession) -> None:
        self.repository = EnquiryRepository(session)

    async def create(self, data: EnquiryCreate) -> Enquiry:
        now = datetime.now(IST).replace(tzinfo=None, microsecond=0)
        try:
            return await self.repository.create(
                full_name=data.full_name,
                phone_number=data.phone_number,
                email=data.email,
                age=data.age,
                experience_level=data.experience_level,
                message=data.message,
                created_at=now,
                updated_at=now,
            )
        except IntegrityError as exc:
            await self.repository.session.rollback()
            raise AppException(
                code="ENQUIRY_CONFLICT",
                message="The enquiry could not be saved due to a data conflict.",
                status_code=409,
            ) from exc

    async def get_by_id(self, enquiry_id: int) -> Enquiry:
        enquiry = await self.repository.get_by_id(enquiry_id)
        if enquiry is None:
            raise self._not_found()
        return enquiry

    async def get_by_phone_number(self, phone_number: str) -> list[Enquiry]:
        """Return all records matching the canonical Indian mobile number."""
        normalized = _normalize_phone_number(phone_number)
        return await self.repository.find_by_phone_number(normalized)

    async def list(self, query: EnquiryListQuery) -> tuple[list[Enquiry], int]:
        return await self.repository.list(query=query)

    async def update_for_visitor(
        self,
        enquiry_id: int,
        data: EnquiryVisitorUpdate,
    ) -> Enquiry:
        enquiry = await self.get_by_id(enquiry_id)
        if enquiry.status == EnquiryStatus.CLOSED:
            raise AppException(
                code="ENQUIRY_CLOSED",
                message="Closed enquiries cannot be updated by visitors.",
                status_code=409,
            )
        return await self._update(enquiry, data)

    async def update_for_internal_team(
        self,
        enquiry_id: int,
        data: EnquiryInternalUpdate,
    ) -> Enquiry:
        enquiry = await self.get_by_id(enquiry_id)
        return await self._update(enquiry, data)

    async def _update(
        self,
        enquiry: Enquiry,
        data: EnquiryVisitorUpdate | EnquiryInternalUpdate,
    ) -> Enquiry:
        values = data.model_dump(exclude_unset=True)
        if "status" in values and values["status"] is not None:
            values["status"] = EnquiryStatus(values["status"])
        try:
            return await self.repository.update(
                enquiry,
                values=values,
                updated_at=datetime.now(IST).replace(tzinfo=None),
            )
        except IntegrityError as exc:
            await self.repository.session.rollback()
            raise AppException(
                code="ENQUIRY_CONFLICT",
                message="The enquiry could not be updated due to a data conflict.",
                status_code=409,
            ) from exc

    @staticmethod
    def _not_found() -> AppException:
        return AppException(
            code="ENQUIRY_NOT_FOUND",
            message="Enquiry not found.",
            status_code=404,
        )
