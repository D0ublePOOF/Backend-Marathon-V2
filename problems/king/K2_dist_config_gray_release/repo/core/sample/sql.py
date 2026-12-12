from pathlib import Path

DIRECTORY = Path(__file__).resolve().parents[2] / "sql" / "sample"
QUERIES = {file.stem: file.read_text(encoding="utf-8") for file in DIRECTORY.glob("*.sql")}


def query(db, statement, **parameters):
    return db.execute(QUERIES[statement], parameters)
