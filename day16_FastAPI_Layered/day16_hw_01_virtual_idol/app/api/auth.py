from fastapi import APIRouter, HTTPException

from app.api.deps import CurrentMemberDep, unauthorized
from app.api.schemas import (
    ErrorResponse,
    LoginRequest,
    MemberSummary,
    RegisterRequest,
    TokenResponse,
)
from app.core.deps import ConnectionDep
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["회원"])


@router.post(
    "/register",
    status_code=201,
    responses={
        409: {"model": ErrorResponse, "description": "아이디 중복"},
        422: {"model": ErrorResponse, "description": "가입 값 형식 오류"},
    },
)
def register(body: RegisterRequest, connection: ConnectionDep) -> MemberSummary:
    """팬 계정을 만든다."""
    member = auth_service.register_fan(
        connection, body.username, body.password, body.nickname
    )
    if member is None:
        raise HTTPException(status_code=409, detail="이미 사용 중인 아이디입니다.")
    return MemberSummary.model_validate(member)


@router.post(
    "/login",
    responses={
        401: {"model": ErrorResponse, "description": "아이디 또는 비밀번호 불일치"},
        422: {"model": ErrorResponse, "description": "로그인 값 형식 오류"},
    },
)
def login(body: LoginRequest, connection: ConnectionDep) -> TokenResponse:
    """로그인하고 60분 동안 사용할 토큰을 받는다."""
    token = auth_service.login(connection, body.username, body.password)
    if token is None:
        raise unauthorized("아이디 또는 비밀번호가 맞지 않습니다.")
    return TokenResponse(access_token=token, token_type="bearer")


@router.get(
    "/me",
    responses={401: {"model": ErrorResponse, "description": "토큰 누락·오류·만료"}},
)
def read_me(member: CurrentMemberDep) -> MemberSummary:
    """토큰 주인의 닉네임과 역할을 조회한다."""
    return MemberSummary.model_validate(member)
