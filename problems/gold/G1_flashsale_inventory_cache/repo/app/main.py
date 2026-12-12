import json
import sys

from app.db import connect, posting
from app.errors import StockError
from app.plans.operations import PLAN_OPERATIONS
from app.plans.immediate import deliver
from app.services.inventory_service import reserve
from app.services.settlement import settle
from app.services.sku import register
from app.services.dock import intake
from app.services.sweeper import expire

OPERATIONS = {
    **PLAN_OPERATIONS, "dock": intake,
    "register": register, "reserve": reserve, "expire": expire, "handover": deliver,
    "confirm": lambda db, body: settle(db, body["reservation_id"], "confirmed"),
    "cancel": lambda db, body: settle(db, body["reservation_id"], "cancelled"),
}


def execute(db, request):
    action = request["action"]
    try:
        with posting(db):
            result = OPERATIONS[action](db, request["body"])
        return {"status": 201 if action in {"register", "reserve"} else 200, "body": result}
    except StockError as exc:
        return {"status": exc.status, "body": {"detail": str(exc)}}


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    connection = connect(sys.argv[1])
    try:
        for line in sys.stdin:
            request = json.loads(line)
            print(json.dumps(execute(connection, request), ensure_ascii=True), flush=True)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
