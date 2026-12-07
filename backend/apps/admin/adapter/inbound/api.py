from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request

from apps.admin.app.admin_service import AdminService
from apps.admin.dependencies import get_admin_service
from apps.admin.domain import summary as rules
from core import auth
from core.schema import ApiModel

# 형식은 docs/specs/api.md
router = APIRouter(prefix="/api", tags=["admin"])

Service = Annotated[AdminService, Depends(get_admin_service)]
User = Annotated[auth.CurrentUser | None, Depends(auth.get_current_user)]


class EventRequest(ApiModel):
    kind: str
    props: dict[str, Any] = {}


class AuditSchema(ApiModel):
    at: datetime
    actor: str
    action: str


def _admin(user: auth.CurrentUser | None) -> str:
    if user is None:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")
    if not auth.is_admin(user.id):
        raise HTTPException(status_code=403, detail="관리자만 볼 수 있습니다.")
    return user.id


@router.post("/events", status_code=204)
def track(body: EventRequest, request: Request, service: Service) -> None:
    try:
        service.track(body.kind, body.props, client=request.client.host if request.client else "unknown")
    except rules.InvalidEvent as error:
        raise HTTPException(status_code=422, detail=str(error))
    except rules.RateLimited as error:
        raise HTTPException(status_code=429, detail=str(error))


@router.get("/admin/summary")
def summary(user: User, service: Service, days: int = 7) -> dict[str, Any]:
    return service.summary(days, _admin(user))


@router.get("/admin/audits", response_model=list[AuditSchema])
def audits(user: User, service: Service) -> list[AuditSchema]:
    return [
        AuditSchema(at=datetime.fromtimestamp(at, UTC), actor=actor, action=action)
        for at, actor, action in service.audits(_admin(user))
    ]
