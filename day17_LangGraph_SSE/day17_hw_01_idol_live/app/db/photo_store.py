import sqlite3
from datetime import datetime
from uuid import uuid4

DAILY_PHOTO_LIMIT = 3
RESERVATION_SECONDS = 600


def reserve_photo(
    connection: sqlite3.Connection, user_number: int, now: datetime
) -> str | None:
    reservation_id = uuid4().hex
    parameters = {
        "reservation_id": reservation_id,
        "user_number": user_number,
        "day": now.date().isoformat(),
        "now": int(now.timestamp()),
        "until": int(now.timestamp()) + RESERVATION_SECONDS,
        "limit": DAILY_PHOTO_LIMIT,
    }
    connection.execute(
        "DELETE FROM photo_usage WHERE user_number = :user_number AND reserved_until <= :now",
        parameters,
    )
    result = connection.execute(
        """
        INSERT INTO photo_usage (reservation_id, user_number, photo_day, reserved_until)
        SELECT :reservation_id, :user_number, :day, :until
        WHERE (
            SELECT COUNT(*) FROM photo_usage
            WHERE user_number = :user_number AND photo_day = :day
              AND (reserved_until IS NULL OR reserved_until > :now)
        ) < :limit
        """,
        parameters,
    )
    return reservation_id if result.rowcount == 1 else None


def deliver_photo(
    connection: sqlite3.Connection,
    reservation_id: str,
    user_number: int,
    now: datetime,
) -> bool:
    result = connection.execute(
        """
        UPDATE photo_usage SET photo_day = :day, reserved_until = NULL
        WHERE reservation_id = :reservation_id
            AND user_number = :user_number
            AND reserved_until > :now
            AND (
                SELECT COUNT(*) FROM photo_usage
                WHERE user_number = :user_number AND photo_day = :day
                  AND reservation_id <> :reservation_id
                  AND (reserved_until IS NULL OR reserved_until > :now)
            ) < :limit
        """,
        {
            "reservation_id": reservation_id,
            "user_number": user_number,
            "day": now.date().isoformat(),
            "now": int(now.timestamp()),
            "limit": DAILY_PHOTO_LIMIT,
        },
    )
    return result.rowcount == 1


def release_photo(connection: sqlite3.Connection, reservation_id: str) -> None:
    connection.execute(
        "DELETE FROM photo_usage WHERE reservation_id = ? AND reserved_until IS NOT NULL",
        (reservation_id,),
    )


def discard_turn_photo(connection: sqlite3.Connection, reservation_id: str) -> None:
    """대화와 함께 저장되지 않은 사진의 예약 또는 사용 확정을 철회한다."""
    connection.execute(
        "DELETE FROM photo_usage WHERE reservation_id = ?", (reservation_id,)
    )
