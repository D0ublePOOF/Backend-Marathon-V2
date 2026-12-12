def release_status(previous: str) -> str:
    return "published" if previous != "published" else previous

