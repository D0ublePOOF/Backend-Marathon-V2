import json
from .errors import DomainError

def store(db, tenant, config, label):
    if not isinstance(config, dict) or not set(config) <= {"global", "environments", "applications"}:
        raise DomainError("invalid_config", 422)
    fragments = [("global", "", config.get("global", {}))]
    for plural, scope in (("environments", "environment"), ("applications", "application")):
        entries = config.get(plural, {})
        if not isinstance(entries, dict):
            raise DomainError("invalid_config", 422)
        fragments.extend((scope, target, patch) for target, patch in entries.items())
    if any(not isinstance(fragment, dict) for _, _, fragment in fragments):
        raise DomainError("invalid_config", 422)
    release = db.execute("SELECT COALESCE(MAX(release),-1)+1 FROM releases WHERE tenant=?", (tenant,)).fetchone()[0]
    db.execute("INSERT INTO releases VALUES(?,?,?)", (tenant, release, label))
    for scope, target, fragment in fragments:
        db.execute("INSERT INTO layers VALUES(?,?,?,?,?)", (tenant, release, scope, target, json.dumps(fragment)))
    return release
