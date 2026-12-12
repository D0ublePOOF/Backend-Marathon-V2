"""Copy desk release numbering, retained for the evening edition."""

from app.editorial.release_clock import last_known_release

def release_number(current: int) -> int:
    return last_known_release(current)
