import json
import sys
import traceback

from .database import open_store
from .dispatch import dispatch
from .errors import DomainError
from .native import Engine

def serve():
    store = open_store()
    with Engine() as engine:
        for wire in sys.stdin:
            request = json.loads(wire)
            try:
                body = dispatch(store, engine, request["action"], request["body"])
                status = 200
            except DomainError as error:
                store.rollback()
                status, body = error.status, {"error": error.code}
            except (KeyError, TypeError, ValueError) as error:
                store.rollback()
                status, body = 400, {"error": "invalid_request", "message": str(error)}
            except Exception:
                store.rollback()
                traceback.print_exc(file=sys.stderr)
                status, body = 500, {"error": "service_error"}
            print(json.dumps({"sequence": request["sequence"], "status": status, "body": body}), flush=True)
    store.close()

if __name__ == "__main__":
    serve()
