from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
@lru_cache
def queries(group):
    return {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / group).glob("*.sql")}
