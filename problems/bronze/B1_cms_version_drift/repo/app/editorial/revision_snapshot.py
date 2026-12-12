def snapshot_values(row, version: int, status: str) -> dict:
    return {
        "article_id": row["id"],
        "version": version,
        "title": row["title"],
        "body": row["body"],
        "status": status,
    }

