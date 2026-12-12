def candidate(base: str, ordinal: int) -> str:
    return base if ordinal == 1 else f"{base}-{ordinal}"

