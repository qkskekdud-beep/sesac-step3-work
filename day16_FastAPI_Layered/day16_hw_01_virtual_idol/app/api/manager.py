from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import require_manager
from app.api.schemas import ErrorResponse, Schedule, ScheduleCreate
from app.core.deps import ConnectionDep
from app.services import schedule_service

router = APIRouter(
    prefix="/manager",
    tags=["매니저"],
    dependencies=[Depends(require_manager)],
    responses={
        401: {"model": ErrorResponse, "description": "토큰 누락·오류·만료"},
        403: {"model": ErrorResponse, "description": "매니저 권한 없음"},
    },
)


@router.post(
    "/schedules",
    status_code=201,
    responses={
        404: {"model": ErrorResponse, "description": "해당 아이돌 없음"},
        409: {
            "model": ErrorResponse,
            "description": "같은 아이돌의 같은 시각 일정 중복",
        },
        422: {"model": ErrorResponse, "description": "일정 등록 값 형식 오류"},
    },
)
def create_schedule(body: ScheduleCreate, connection: ConnectionDep) -> Schedule:
    """아이돌 일정을 등록한다."""
    try:
        schedule = schedule_service.create_schedule(
            connection, body.idol_number, body.title, body.kind, body.starts_at
        )
    except schedule_service.IdolNotFoundError as error:
        raise HTTPException(
            status_code=404, detail="아이돌을 찾을 수 없습니다."
        ) from error
    if schedule is None:
        raise HTTPException(
            status_code=409, detail="이 아이돌의 같은 시각에 이미 일정이 있습니다."
        )
    return Schedule.model_validate(schedule)
