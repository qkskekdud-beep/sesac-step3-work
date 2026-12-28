import sqlite3
from _thread import LockType
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any


@dataclass
class PreparedPhoto:
    reservation_id: str
    path: Path


@dataclass
class ChatContext:
    connection: sqlite3.Connection
    user_number: int
    idol_number: int
    profile: dict[str, Any]
    memories: list[str]
    now: datetime
    lock: LockType = field(default_factory=Lock)
    pending_memories: list[str] = field(default_factory=list)
    photo_attempted: bool = False
    photo: PreparedPhoto | None = None
