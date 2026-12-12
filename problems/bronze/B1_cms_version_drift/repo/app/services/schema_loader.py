from pathlib import Path


def schema_text() -> str:
    app_dir = Path(__file__).resolve().parents[1]
    return (app_dir / "schema.sql").read_text(encoding="utf-8")
