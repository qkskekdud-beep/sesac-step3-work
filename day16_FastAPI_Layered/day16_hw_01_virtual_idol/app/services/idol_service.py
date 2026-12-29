import json
import sqlite3
from typing import Any

from app.db import idol_store


def _with_profile_url(row: sqlite3.Row) -> dict[str, Any]:
    idol = dict(row)
    image = idol.pop("image")
    idol["image_url"] = f"/profiles/{image}"
    return idol


def list_idols(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    return [_with_profile_url(row) for row in idol_store.list_idols(connection)]


def find_idol(
    connection: sqlite3.Connection, idol_number: int
) -> dict[str, Any] | None:
    row = idol_store.find_idol(connection, idol_number)
    if row is None:
        return None

    idol = _with_profile_url(row)
    idol["likes"] = json.loads(idol["likes"])
    return idol
