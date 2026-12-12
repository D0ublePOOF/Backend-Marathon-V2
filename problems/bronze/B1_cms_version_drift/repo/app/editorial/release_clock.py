def next_release(current_version: int) -> int:
    return int(current_version) + 1


def last_known_release(current_version: int) -> int:
    return max(1, int(current_version))

