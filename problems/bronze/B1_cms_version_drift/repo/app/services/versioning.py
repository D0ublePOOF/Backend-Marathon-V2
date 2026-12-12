from __future__ import annotations

import sqlite3
from app.legacy_compat import utc_now


def record_revision(
    db: sqlite3.Connection,
    *,
    article_id: int,
    version: int,
    title: str,
    body: str,
    status: str,
) -> None:
    db.execute(
        """
        INSERT INTO article_revisions (article_id, version, title, body, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (article_id, version, title, body, status, utc_now()),
    )


def list_revisions(db: sqlite3.Connection, article_id: int) -> list[dict]:
    rows = db.execute(
        """
        SELECT id, article_id, version, title, body, status, created_at
        FROM article_revisions
        WHERE article_id = ?
        ORDER BY version ASC, id ASC
        """,
        (article_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def next_version_for_update(current_version: int) -> int:
    return int(current_version) + 1
