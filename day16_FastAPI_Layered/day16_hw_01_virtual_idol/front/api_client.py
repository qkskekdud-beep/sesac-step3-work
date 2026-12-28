import os
from typing import Any

import httpx

API_URL = os.getenv("IDOL_API_URL", "http://127.0.0.1:8016").rstrip("/")
CHAT_TIMEOUT = 360.0


class APIError(Exception):
    def __init__(
        self, message: str, *, status: int | None = None, timed_out: bool = False
    ):
        super().__init__(message)
        self.status = status
        self.timed_out = timed_out


def request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    body: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    timeout: float = 10.0,
) -> Any:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = httpx.request(
            method,
            f"{API_URL}{path}",
            headers=headers,
            json=body,
            params=params,
            timeout=httpx.Timeout(timeout, connect=5.0),
        )
    except httpx.TimeoutException:
        raise APIError(
            "서버 응답을 기다리는 시간이 초과됐어요.", timed_out=True
        ) from None
    except httpx.RequestError:
        raise APIError(
            "API 서버에 연결할 수 없어요. 서버 주소와 실행 상태를 확인해 주세요."
        ) from None

    if response.status_code == 204:
        return None

    try:
        data = response.json()
    except ValueError:
        raise APIError(
            "API 서버의 응답을 읽을 수 없어요.", status=response.status_code
        ) from None

    if not response.is_success:
        detail = data.get("detail") if isinstance(data, dict) else None
        message = detail if isinstance(detail, str) else "요청을 처리할 수 없어요."
        raise APIError(message, status=response.status_code)
    return data


def image_url(path: str) -> str:
    return f"{API_URL}{path}"
