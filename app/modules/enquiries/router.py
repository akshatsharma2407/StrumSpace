from __future__ import annotations

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.dependencies import get_db_session
from app.modules.enquiries.schemas import (
    EnquiryCreate,
    EnquiryInternalResponse,
    EnquiryInternalUpdate,
    EnquiryListQuery,
    EnquiryListResponse,
    EnquiryVisitorResponse,
    EnquiryVisitorUpdate,
)
from app.modules.enquiries.service import EnquiryService

SessionDependency = Annotated[AsyncSession, Depends(get_db_session)]
EnquiryId = Annotated[int, Path(gt=0)]
IST = ZoneInfo("Asia/Kolkata")


def _localize_enquiry(enquiry: object) -> object:
    for field in ("created_at", "updated_at", "last_contacted_at", "next_follow_up_at"):
        value = getattr(enquiry, field, None)
        if value is not None and value.tzinfo is None:
            setattr(enquiry, field, value.replace(tzinfo=IST))
    return enquiry


router = APIRouter(prefix="/enquiries", tags=["enquiries"])
internal_router = APIRouter(prefix="/internal/enquiries", tags=["internal enquiries"])


@router.post("", response_model=EnquiryVisitorResponse, status_code=201)
async def create_enquiry(data: EnquiryCreate, session: SessionDependency) -> EnquiryVisitorResponse:
    enquiry = await EnquiryService(session).create(data)
    return EnquiryVisitorResponse.model_validate(_localize_enquiry(enquiry))


@router.get("/{enquiry_id}", response_model=EnquiryVisitorResponse)
async def get_enquiry(enquiry_id: EnquiryId, session: SessionDependency) -> EnquiryVisitorResponse:
    enquiry = await EnquiryService(session).get_by_id(enquiry_id)
    return EnquiryVisitorResponse.model_validate(_localize_enquiry(enquiry))


@router.get("", response_model=EnquiryListResponse[EnquiryInternalResponse])
async def list_enquiries(
    query: Annotated[EnquiryListQuery, Depends()],
    session: SessionDependency,
) -> EnquiryListResponse[EnquiryInternalResponse]:
    items, total = await EnquiryService(session).list(query)
    return EnquiryListResponse[EnquiryInternalResponse](
        items=[EnquiryInternalResponse.model_validate(_localize_enquiry(item)) for item in items],
        total=total,
        limit=query.limit,
        offset=query.offset,
    )


@router.patch("/{enquiry_id}", response_model=EnquiryVisitorResponse)
async def update_enquiry(
    enquiry_id: EnquiryId,
    data: EnquiryVisitorUpdate,
    session: SessionDependency,
) -> EnquiryVisitorResponse:
    enquiry = await EnquiryService(session).update_for_visitor(enquiry_id, data)
    return EnquiryVisitorResponse.model_validate(_localize_enquiry(enquiry))


@internal_router.get("", response_model=EnquiryListResponse[EnquiryInternalResponse])
async def list_internal_enquiries(
    query: Annotated[EnquiryListQuery, Depends()],
    session: SessionDependency,
) -> EnquiryListResponse[EnquiryInternalResponse]:
    items, total = await EnquiryService(session).list(query)
    return EnquiryListResponse[EnquiryInternalResponse](
        items=[EnquiryInternalResponse.model_validate(_localize_enquiry(item)) for item in items],
        total=total,
        limit=query.limit,
        offset=query.offset,
    )


@internal_router.get("/{enquiry_id}", response_model=EnquiryInternalResponse)
async def get_internal_enquiry(
    enquiry_id: EnquiryId,
    session: SessionDependency,
) -> EnquiryInternalResponse:
    enquiry = await EnquiryService(session).get_by_id(enquiry_id)
    return EnquiryInternalResponse.model_validate(_localize_enquiry(enquiry))


@internal_router.patch("/{enquiry_id}", response_model=EnquiryInternalResponse)
async def update_internal_enquiry(
    enquiry_id: EnquiryId,
    data: EnquiryInternalUpdate,
    session: SessionDependency,
) -> EnquiryInternalResponse:
    enquiry = await EnquiryService(session).update_for_internal_team(enquiry_id, data)
    return EnquiryInternalResponse.model_validate(_localize_enquiry(enquiry))
