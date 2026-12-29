import sqlite3


def initialize_account_tables(connection: sqlite3.Connection) -> None:
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_number INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                nickname TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('fan', 'manager'))
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY NOT NULL,
                user_number INTEGER NOT NULL REFERENCES users(user_number) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                memory_number INTEGER PRIMARY KEY,
                user_number INTEGER NOT NULL REFERENCES users(user_number) ON DELETE CASCADE,
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                content TEXT NOT NULL
            )
            """
        )
