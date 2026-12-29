import hashlib
import secrets
import sqlite3
from time import time
from typing import Any

from app.db import account_store

SESSION_DURATION = 60 * 60


def _hash_password(password: str, salt: bytes) -> str:
    # OWASP 권장 scrypt 설정 중 메모리 32 MiB 구성을 사용한다.
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**15,
        r=8,
        p=3,
        maxmem=64 * 1024**2,
        dklen=32,
    )
    return f"{salt.hex()}${digest.hex()}"


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def ensure_manager(connection: sqlite3.Connection) -> None:
    if account_store.find_user(connection, "manager") is None:
        password_hash = _hash_password("manager1234", secrets.token_bytes(16))
        with connection:
            account_store.add_user(
                connection, "manager", password_hash, "매니저", "manager"
            )


def register_fan(
    connection: sqlite3.Connection, username: str, password: str, nickname: str
) -> dict[str, Any] | None:
    password_hash = _hash_password(password, secrets.token_bytes(16))
    with connection:
        user = account_store.add_user(
            connection, username, password_hash, nickname, "fan"
        )
    return dict(user) if user is not None else None


def login(connection: sqlite3.Connection, username: str, password: str) -> str | None:
    user = account_store.find_user(connection, username)
    if user is None:
        return None

    saved = user["password_hash"]
    salt = bytes.fromhex(saved.split("$", 1)[0])
    if not secrets.compare_digest(_hash_password(password, salt), saved):
        return None

    token = secrets.token_urlsafe(32)
    with connection:
        account_store.add_session(
            connection,
            _token_hash(token),
            user["user_number"],
            int(time()) + SESSION_DURATION,
        )
    return token


def find_current_member(
    connection: sqlite3.Connection, token: str
) -> dict[str, Any] | None:
    user = account_store.find_session_user(connection, _token_hash(token), int(time()))
    return dict(user) if user is not None else None
