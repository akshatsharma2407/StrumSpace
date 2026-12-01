from fastapi import APIRouter

from app.api.v1 import health
from app.modules.enquiries.router import internal_router as internal_enquiries_router
from app.modules.enquiries.router import router as enquiries_router

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(enquiries_router)
router.include_router(internal_enquiries_router)
