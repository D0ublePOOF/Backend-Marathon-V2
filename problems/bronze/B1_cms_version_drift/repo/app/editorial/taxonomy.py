def sections(tags: str) -> set[str]:
    if isinstance(tags, str):
        values = tags.split(",")
    else:
        values = tags or []
    return {str(part).strip() for part in values if str(part).strip()}

