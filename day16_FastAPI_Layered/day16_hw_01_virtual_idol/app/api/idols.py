from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from app.api.schemas import ErrorResponse, IdolList, IdolNumber, IdolProfile
from app.core.deps import ConnectionDep
from app.services import idol_service

router = APIRouter(prefix="/idols", tags=["아이돌"])


@router.get("")
def read_idols(connection: ConnectionDep) -> IdolList:
    """아이돌 선택 목록을 아이돌 번호순으로 조회한다."""
    return IdolList.model_validate({"items": idol_service.list_idols(connection)})


@router.get(
    "/{idol_number}",
    responses={
        404: {"model": ErrorResponse, "description": "해당 아이돌 없음"},
        422: {"model": ErrorResponse, "description": "아이돌 번호 형식 오류"},
    },
)
def read_idol(
    idol_number: Annotated[IdolNumber, Path()], connection: ConnectionDep
) -> IdolProfile:
    """아이돌 한 명의 상세 프로필과 사진 주소를 조회한다."""
    idol = idol_service.find_idol(connection, idol_number)
    if idol is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return IdolProfile.model_validate(idol)
