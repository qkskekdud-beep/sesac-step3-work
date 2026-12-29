import sqlite3


def initialize_chat_tables(connection: sqlite3.Connection) -> None:
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_turns (
                turn_number INTEGER PRIMARY KEY,
                user_number INTEGER NOT NULL REFERENCES users(user_number) ON DELETE CASCADE,
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                message TEXT NOT NULL,
                reply TEXT NOT NULL,
                image_url TEXT
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS chat_turns_by_member_and_idol
            ON chat_turns (user_number, idol_number, turn_number)
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS photo_usage (
                reservation_id TEXT PRIMARY KEY NOT NULL,
                user_number INTEGER NOT NULL REFERENCES users(user_number) ON DELETE CASCADE,
                photo_day TEXT NOT NULL,
                reserved_until INTEGER
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS photo_usage_by_member_and_day
            ON photo_usage (user_number, photo_day)
            """
        )
