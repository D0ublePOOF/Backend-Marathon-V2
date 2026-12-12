from .params import statements


def envelope(db, seq):
    return db.execute(statements["lookup"], {"seq": seq}).fetchone()


def attach(db, command, seq):
    db.execute(statements["attach"], {"seq": seq, "color": command["color"], "release": command["release"]})
    db.executemany(statements["progress"], ({"seq": seq, "subscriber": group, "due": command["release"]}
                                            for group in command["targets"]))


def delivery(db, scope, key):
    return db.execute(statements["queue_item"], {**scope, "key": key}).fetchone()


def delay(db, seq, group, due):
    db.execute(statements["set_due"], {"seq": seq, "subscriber": group, "due": due})
