from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response

from app.api.deps import CurrentMemberDep
from app.api.schemas import ErrorResponse, MemoryList, MemoryNumber
from app.core.deps import ConnectionDep
from app.services import memory_service

router = APIRouter(
    prefix="/memories",
    tags=["메모"],
    responses={401: {"model": ErrorResponse, "description": "토큰 누락·오류·만료"}},
)


@router.get("")
def read_memories(connection: ConnectionDep, member: CurrentMemberDep) -> MemoryList:
    """내 계정에 남은 메모를 조회한다."""
    memories = memory_service.list_memories(connection, member["user_number"])
    return MemoryList.model_validate({"items": memories})


@router.delete(
    "/{memory_number}",
    status_code=204,
    response_class=Response,
    responses={
        404: {"model": ErrorResponse, "description": "해당 번호의 내 메모 없음"},
        422: {"model": ErrorResponse, "description": "메모 번호 형식 오류"},
    },
)
def delete_memory(
    memory_number: Annotated[MemoryNumber, Path()],
    connection: ConnectionDep,
    member: CurrentMemberDep,
) -> Response:
    """내 메모 한 개를 삭제한다."""
    if not memory_service.delete_memory(
        connection, member["user_number"], memory_number
    ):
        raise HTTPException(status_code=404, detail="메모를 찾을 수 없습니다.")
    return Response(status_code=204)
