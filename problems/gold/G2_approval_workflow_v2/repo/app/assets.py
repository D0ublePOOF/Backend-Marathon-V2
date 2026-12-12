import json
from functools import lru_cache
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "catalog"


@lru_cache
def catalog(name):
    return json.loads((CATALOG / (name + ".json")).read_text(encoding="utf-8"))


def preset(code):
    if code not in catalog("directory"):
        raise LookupError("Unknown workflow card")
    return json.loads((CATALOG / "cards" / (code + ".json")).read_text(encoding="utf-8"))
