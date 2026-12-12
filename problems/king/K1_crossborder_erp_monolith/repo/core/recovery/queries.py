from ..database import ROOT

SQL = {p.stem: p.read_text("utf-8") for p in (ROOT / "sql/recovery").glob("*.sql")}


def one(db, key, *fields):
    return db.execute(SQL[key], fields).fetchone()


def scan(db, key, *fields):
    return db.execute(SQL[key], fields).fetchall()


def submit(db, key, *fields):
    return db.execute(SQL[key], fields).rowcount
