import json
import os
from collections.abc import Iterator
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


def stream_chat(
    idol_number: int, message: str, token: str
) -> Iterator[tuple[str, dict[str, Any]]]:
    interrupted = "연결이 끊겼어요. 지난 대화에서 저장 여부를 확인해 주세요."
    try:
        with httpx.stream(
            "POST",
            f"{API_URL}/chats/{idol_number}/messages/stream",
            headers={"Authorization": f"Bearer {token}", "Accept": "text/event-stream"},
            json={"message": message},
            timeout=httpx.Timeout(CHAT_TIMEOUT, connect=5.0),
        ) as response:
            if not response.is_success:
                response.read()
                try:
                    detail = response.json().get("detail")
                except (ValueError, AttributeError):
                    detail = None
                raise APIError(
                    detail or "요청을 처리할 수 없어요.", status=response.status_code
                )

            name = ""
            data_lines: list[str] = []
            for line in response.iter_lines():
                if line:
                    field, _, value = line.partition(":")
                    if field == "event":
                        name = value.removeprefix(" ")
                    elif field == "data":
                        data_lines.append(value.removeprefix(" "))
                    continue
                if data_lines and name in {"status", "text_chunk", "done"}:
                    data = json.loads("\n".join(data_lines))
                    key = {
                        "status": "message",
                        "text_chunk": "text",
                        "done": "image_url",
                    }[name]
                    value = data[key]
                    if not isinstance(value, str) and not (
                        name == "done" and value is None
                    ):
                        raise ValueError("잘못된 이벤트 값")
                    yield name, data
                    if name == "done":
                        return
                name = ""
                data_lines.clear()
    except httpx.TimeoutException:
        raise APIError(
            "응답 대기 시간이 지났어요. 지난 대화를 확인해 주세요.", timed_out=True
        ) from None
    except httpx.RequestError:
        raise APIError(interrupted) from None
    except (ValueError, KeyError, TypeError):
        raise APIError(
            "대화 이벤트를 읽을 수 없어요. 지난 대화를 확인해 주세요."
        ) from None
    raise APIError(interrupted)
