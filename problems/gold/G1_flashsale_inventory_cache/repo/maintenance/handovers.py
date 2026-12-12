"""Export daily local-time picking exceptions to the warehouse shift lead."""
import argparse
import csv
import sqlite3
import sys


def export(db, writer, since, until):
    writer.writerow(("sku", "receipt", "state", "units", "cutoff"))
    writer.writerows(db.execute("""
        SELECT sku,receipt,status,qty,expires_at FROM reservations
        WHERE status IN ('expired','cancelled') AND expires_at >= ? AND expires_at < ?
        ORDER BY expires_at,reservation_id
    """, (since, until)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    parser.add_argument("since", type=int)
    parser.add_argument("until", type=int)
    args = parser.parse_args()
    with sqlite3.connect(args.database) as db:
        export(db, csv.writer(sys.stdout), args.since, args.until)
