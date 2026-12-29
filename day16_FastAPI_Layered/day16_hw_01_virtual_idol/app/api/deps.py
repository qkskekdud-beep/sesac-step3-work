from typing import Annotated, Any

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.deps import ConnectionDep
from app.services import auth_service

bearer = HTTPBearer(auto_error=False)


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_member(
    connection: ConnectionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> dict[str, Any]:
    if credentials is not None:
        member = auth_service.find_current_member(connection, credentials.credentials)
        if member is not None:
            return member
    raise unauthorized("유효한 로그인 토큰이 필요합니다.")


CurrentMemberDep = Annotated[dict[str, Any], Depends(get_current_member)]


def require_manager(member: CurrentMemberDep) -> None:
    if member["role"] != "manager":
        raise HTTPException(status_code=403, detail="매니저 권한이 필요합니다.")
