from database import open_spool
from transaction import batch
from subscriptions import catalog, subscribe
from publish import publish
from claim import claim
from acknowledge import acknowledge
from redrive import redrive
from receipt import inspect
from reporting import report
from errors import Disposition
from settlements import settle_batch
from sweeper import plan, apply_plan
from classroom.bus import handlers
from checkpoint.bus import HANDLERS as checkpoints

class Spool:
    def __init__(self, file):
        self.db = open_spool(file)

    def close(self):
        self.db.close()

    def dispatch(self, command):
        op = command["op"]
        if op == "health":
            return {"ready": True}
        if op == "inspect":
            return inspect(self.db, command)
        if op == "report":
            return report(self.db, command)
        # A catalog response pairs its revision with the rows from the same snapshot.
        operations = {"catalog": catalog, "subscribe": subscribe, "publish": publish, "claim": claim,
                      "ack": acknowledge, "nack": acknowledge, "redrive": redrive,
                      "settleBatch": settle_batch, "sweepPlan": plan, "sweepCommit": apply_plan, **handlers, **checkpoints}
        with batch(self.db):
            if op.startswith("board"):
                from relief.desk import dispatch
                return dispatch(self.db, command)
            handler = operations.get(op)
            if handler:
                return handler(self.db, command)
        raise Disposition("INVALID")
