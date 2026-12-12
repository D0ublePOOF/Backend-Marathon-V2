"""Legacy serialization helpers grafted from older Conduit CMS layer."""

from __future__ import annotations

from datetime import datetime, timezone

from app.editorial.tag_storage import decode_tags


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def serialize_article(row) -> dict:
    return {
        "id": row["id"],
        "slug": row["slug"],
        "title": row["title"],
        "body": row["body"],
        "tags": decode_tags(row["tags"]),
        "status": row["status"],
        "locked": bool(row["locked"]),
        "version": int(row["version"]),
        "author": row["author"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
