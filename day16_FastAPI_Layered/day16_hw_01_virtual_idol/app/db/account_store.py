import sqlite3


def add_user(
    connection: sqlite3.Connection,
    username: str,
    password_hash: str,
    nickname: str,
    role: str,
) -> sqlite3.Row | None:
    return connection.execute(
        """
        INSERT INTO users (username, password_hash, nickname, role)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (username) DO NOTHING
        RETURNING nickname, role
        """,
        (username, password_hash, nickname, role),
    ).fetchone()


def find_user(connection: sqlite3.Connection, username: str) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT user_number, password_hash
        FROM users
        WHERE username = ?
        """,
        (username,),
    ).fetchone()


def add_session(
    connection: sqlite3.Connection,
    token_hash: str,
    user_number: int,
    expires_at: int,
) -> None:
    connection.execute(
        "INSERT INTO sessions (token_hash, user_number, expires_at) VALUES (?, ?, ?)",
        (token_hash, user_number, expires_at),
    )


def find_session_user(
    connection: sqlite3.Connection, token_hash: str, now: int
) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT users.user_number, users.nickname, users.role
        FROM sessions
        JOIN users ON users.user_number = sessions.user_number
        WHERE sessions.token_hash = ? AND sessions.expires_at > ?
        """,
        (token_hash, now),
    ).fetchone()
