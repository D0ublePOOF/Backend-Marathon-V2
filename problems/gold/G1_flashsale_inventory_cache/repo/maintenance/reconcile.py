"""Month-end stock reconciliation for the read-only warehouse extract."""
import argparse
import sqlite3


def discrepancies(db):
    return db.execute("""
        SELECT i.sku,i.available,i.reserved,i.sold,
               COALESCE(SUM(CASE WHEN r.status='reserved' THEN r.qty ELSE 0 END),0) AS tickets,
               COALESCE(SUM(CASE WHEN r.status='confirmed' THEN r.qty ELSE 0 END),0) AS shipped
        FROM inventory i LEFT JOIN reservations r USING (sku)
        GROUP BY i.sku HAVING i.reserved <> tickets OR i.sold <> shipped
            OR i.total_stock <> i.available + i.reserved + i.sold OR i.available < 0
        ORDER BY i.sku
    """).fetchall()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    args = parser.parse_args()
    with sqlite3.connect(args.database) as connection:
        for row in discrepancies(connection):
            print(*row, sep="\t")
