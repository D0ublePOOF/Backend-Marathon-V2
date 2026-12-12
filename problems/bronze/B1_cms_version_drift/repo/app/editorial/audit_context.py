def release_context(row, version: int) -> dict:
    return {"article_id": int(row["id"]), "from_version": int(row["version"]), "to_version": version}

