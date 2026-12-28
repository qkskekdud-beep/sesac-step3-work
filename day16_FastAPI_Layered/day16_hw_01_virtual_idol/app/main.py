import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, chats, idols, manager, memories, schedules
from app.core.config import PHOTOS_DIR, PROFILES_DIR
from app.db.account_schema import initialize_account_tables
from app.db.bootstrap import initialize_database
from app.db.chat_schema import initialize_chat_tables
from app.db.connection import open_connection
from app.services import auth_service

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    with closing(open_connection()) as connection:
        initialize_account_tables(connection)
        auth_service.ensure_manager(connection)
        initialize_chat_tables(connection)
    PHOTOS_DIR.mkdir(exist_ok=True)
    yield


app = FastAPI(title="버추얼 아이돌 챗봇 API", lifespan=lifespan)
app.include_router(idols.router)
app.include_router(schedules.router)
app.include_router(auth.router)
app.include_router(memories.router)
app.include_router(manager.router)
app.include_router(chats.router)
app.mount("/profiles", StaticFiles(directory=PROFILES_DIR), name="profiles")
app.mount("/photos", StaticFiles(directory=PHOTOS_DIR, check_dir=False), name="photos")


@app.exception_handler(RequestValidationError)
async def invalid_request(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    field = error.errors()[0]["loc"][-1]
    detail = {
        "idol_number": "아이돌 번호는 1 이상의 정수여야 합니다.",
        "memory_number": "메모 번호는 1 이상의 정수여야 합니다.",
        "message": "메시지는 공백이 아닌 문자열이어야 합니다.",
        "month": "달은 실제 달을 나타내는 YYYY-MM 형식이어야 합니다.",
        "starts_at": "시작 시각은 실제 날짜와 시각을 담은 YYYY-MM-DDTHH:MM 형식이어야 합니다.",
    }.get(field, "요청 값의 형식이 올바르지 않습니다.")
    return JSONResponse(status_code=422, content={"detail": detail})
