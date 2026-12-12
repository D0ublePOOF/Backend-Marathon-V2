def editor_name(data) -> str:
    name = data.get("author")
    if not name:
        return "anonymous"
    return str(name).strip() or "anonymous"
