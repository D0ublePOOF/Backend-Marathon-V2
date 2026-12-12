from ..database import ROOT

QUERIES = {path.stem: path.read_text("utf-8") for path in (ROOT / "sql/evidence").glob("*.sql")}
