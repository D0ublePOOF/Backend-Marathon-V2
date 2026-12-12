from ..database import ROOT

COMMANDS = {file.stem: file.read_text("utf-8") for file in (ROOT / "sql/closeout").glob("*.sql")}


def one(db, key, *fields):
    return db.execute(COMMANDS[key], fields).fetchone()


def many(db, key, *fields):
    return db.execute(COMMANDS[key], fields).fetchall()


def run(db, key, *fields):
    return db.execute(COMMANDS[key], fields).rowcount
