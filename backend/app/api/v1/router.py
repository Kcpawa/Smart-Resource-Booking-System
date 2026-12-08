from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.endpoints import auth, bookings, dashboard, resource_types, resources, roles, users
from app.core.database import get_db

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(resources.router, prefix="/resources", tags=["Resources"])
api_router.include_router(
    resource_types.router, prefix="/resource-types", tags=["Resource types"]
)
api_router.include_router(bookings.router, prefix="/bookings", tags=["Bookings"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(users.router, prefix="/users", tags=["Users (admin)"])
api_router.include_router(roles.router, prefix="/roles", tags=["Roles (admin)"])


@api_router.get("/health", tags=["Health"], summary="Service and database health check")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}

