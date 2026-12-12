import json
from .merge import overlay

def assemble(db, tenant, release, env, app):
    base = db.execute("SELECT defaults FROM tenants WHERE tenant=?", (tenant,)).fetchone()
    result = json.loads(base[0])
    for scope, target in [("global",""), ("application",app), ("environment",env)]:
        row = db.execute("SELECT fragment FROM layers WHERE tenant=? AND release=? AND scope=? AND target=?",
                         (tenant, release, scope, target)).fetchone()
        if row:
            result = overlay(result, json.loads(row[0]))
    return result

def resolve(db, engine, tenant, plan, body):
    subject = body["subject"]
    salt = plan["salt"].encode("utf-8").hex()
    encoded = subject.encode("utf-8").hex()
    bucket, branch = engine.call("bucket", salt, encoded, plan["weight"])
    release = plan["stable"]
    if branch == "candidate" and plan["candidate"] is not None:
        release = plan["candidate"]
    return {"subject": subject, "generation": plan["generation"], "bucket": int(bucket), "release": release,
            "values": assemble(db, tenant, release, body["environment"], body["application"])}
