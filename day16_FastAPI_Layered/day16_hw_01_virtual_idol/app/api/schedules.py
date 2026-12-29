from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.api.schemas import ErrorResponse, IdolNumber, ScheduleList
from app.core.deps import ConnectionDep
from app.services import schedule_service

router = APIRouter(prefix="/schedules", tags=["일정"])


@router.get(
    "",
    responses={
        422: {"model": ErrorResponse, "description": "아이돌 번호 또는 달 형식 오류"}
    },
)
def read_schedules(
    connection: ConnectionDep,
    idol_number: Annotated[IdolNumber | None, Query()] = None,
    month: Annotated[str | None, Query(pattern=r"^[0-9]{4}-[0-9]{2}$")] = None,
) -> ScheduleList:
    """아이돌과 달 조건에 맞는 공개 일정을 시작 시각순으로 조회한다."""
    if month is not None:
        try:
            date.fromisoformat(f"{month}-01")
        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail="달은 실제 달을 나타내는 YYYY-MM 형식이어야 합니다.",
            ) from error

    schedules = schedule_service.list_schedules(connection, idol_number, month)
    return ScheduleList.model_validate({"items": schedules})
