"""Treasury's overnight flat-file handoff, retained for bank reconciliation jobs."""
import argparse
import csv
import json
import sys
from pathlib import Path
from database import connect
from reports import report

def main():
    formats = {p.stem: p for p in Path(__file__).with_name("formats").glob("*.json")}
    cli = argparse.ArgumentParser()
    cli.add_argument("database")
    cli.add_argument("format", choices=sorted(formats))
    args = cli.parse_args()
    spec = json.loads(formats[args.format].read_text(encoding="utf-8"))
    db = connect(args.database)
    try:
        rows = report(db, spec["report"])["rows"]
        printer = csv.writer(sys.stdout, delimiter=spec["delimiter"], lineterminator="\n")
        printer.writerow(spec["header"])
        printer.writerows([r[key] for key in spec["fields"]] for r in rows)
    finally:
        db.close()

if __name__ == "__main__":
    main()
