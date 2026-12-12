from fastapi import APIRouter, Request
from app.reports.daybook import daybook
from app.reports.tenders import router as tender_routes

router = APIRouter()
router.include_router(tender_routes)


@router.get("/counter/v1/daybook")
def register_report(request: Request):
    with request.app.state.SessionLocal() as db:
        return daybook(db)
