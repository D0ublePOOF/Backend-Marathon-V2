import json
from .database import ROOT
from .errors import DomainError
from .merge import overlay

CARDS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "catalog/profiles").glob("*.json")}

def defaults(profile, custom):
    if profile not in CARDS or not isinstance(custom, dict):
        raise DomainError("invalid_profile", 422)
    return overlay(CARDS[profile]["defaults"], custom)
