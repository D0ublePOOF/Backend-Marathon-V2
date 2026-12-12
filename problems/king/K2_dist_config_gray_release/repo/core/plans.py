from .errors import DomainError

def at(db, tenant, generation):
    row = db.execute("SELECT generation,stable,candidate,weight,salt FROM plans WHERE tenant=? AND generation=?",
                     (tenant, generation)).fetchone()
    if not row:
        raise DomainError("unknown_generation", 404)
    return dict(row)

def head(db, tenant):
    row = db.execute("SELECT generation FROM tenants WHERE tenant=?", (tenant,)).fetchone()
    if not row:
        raise DomainError("unknown_tenant", 404)
    return at(db, tenant, row[0])

def append(db, tenant, action, state):
    db.execute("INSERT INTO plans(tenant,generation,stable,candidate,weight,salt,operation) VALUES(?,?,?,?,?,?,?)",
               (tenant,state["generation"],state["stable"],state["candidate"],state["weight"],state["salt"],action))
    db.execute("UPDATE tenants SET generation=? WHERE tenant=?", (state["generation"],tenant))
    return state
