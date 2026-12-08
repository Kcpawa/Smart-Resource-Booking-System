from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas import DashboardSummary
from app.services.dashboard_service import DashboardService

router = APIRouter()


@router.get("/summary", response_model=DashboardSummary, summary="Dashboard statistics")
def summary(db: DbSession, user: CurrentUser) -> DashboardSummary:
    return DashboardService(db, actor=user).summary()
