from functools import lru_cache
from pathlib import Path
ROOT = Path(__file__).resolve().parent

@lru_cache
def load(section):
    return {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / section).glob("*.sql")}
