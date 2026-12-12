"""Copy desk release numbering, retained for the evening edition."""

from app.editorial.release_clock import next_release

def release_number(current: int) -> int:
    return next_release(current)
