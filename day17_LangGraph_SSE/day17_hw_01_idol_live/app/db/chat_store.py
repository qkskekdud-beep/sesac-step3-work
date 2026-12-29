import sqlite3


def add_turn(
    connection: sqlite3.Connection,
    user_number: int,
    idol_number: int,
    message: str,
    reply: str,
    image_url: str | None,
) -> None:
    connection.execute(
        """
        INSERT INTO chat_turns (user_number, idol_number, message, reply, image_url)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_number, idol_number, message, reply, image_url),
    )


def list_turns(
    connection: sqlite3.Connection, user_number: int, idol_number: int
) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT message, reply, image_url
        FROM chat_turns
        WHERE user_number = ? AND idol_number = ?
        ORDER BY turn_number
        """,
        (user_number, idol_number),
    ).fetchall()


def recent_turns(
    connection: sqlite3.Connection,
    user_number: int,
    idol_number: int,
    count: int,
) -> list[sqlite3.Row]:
    rows = connection.execute(
        """
        SELECT message, reply
        FROM chat_turns
        WHERE user_number = ? AND idol_number = ?
        ORDER BY turn_number DESC
        LIMIT ?
        """,
        (user_number, idol_number, count),
    ).fetchall()
    return rows[::-1]
