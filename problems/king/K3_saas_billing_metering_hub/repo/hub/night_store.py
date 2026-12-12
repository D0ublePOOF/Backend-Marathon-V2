import json


def batch(db, tenant, run):
    return db.execute("SELECT * FROM night_run WHERE tenant=? AND run=?", (tenant, run)).fetchone()


def steps(db, tenant, run):
    return db.execute("SELECT * FROM night_step WHERE tenant=? AND run=? ORDER BY place",
                      (tenant, run)).fetchall()


def view(db, tenant, run):
    current = batch(db, tenant, run)
    if current is None:
        return None
    results = []
    for row in steps(db, tenant, run):
        item = {key: row[key] for key in ('period', 'ticket', 'state')}
        item['expect'] = str(row['expect'])
        if row['answer']:
            item['answer'] = json.loads(row['answer'])
        results.append(item)
    return {"run": run, "state": current["state"], "fence": str(current["fence"]),
            "owner": current["owner"], "expires": current["expires"], "steps": results}


def new(db, tenant, run, items):
    db.execute("INSERT INTO night_run(tenant,run,state) VALUES(?,?,'pending')", (tenant, run))
    db.executemany("INSERT INTO night_step VALUES(?,?,?,?,?,?,'pending',NULL)",
                   [(tenant, run, i, item['period'], item['ticket'], int(item['expect']))
                    for i, item in enumerate(items)])


def finish_step(db, tenant, run, place, state, answer):
    db.execute("UPDATE night_step SET state=?,answer=? WHERE tenant=? AND run=? AND place=?",
               (state, json.dumps(answer, ensure_ascii=False), tenant, run, place))


def mark(db, tenant, run, state):
    db.execute("UPDATE night_run SET state=?,owner=NULL,expires=NULL WHERE tenant=? AND run=?",
               (state, tenant, run))
