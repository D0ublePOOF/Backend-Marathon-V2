"""Run scheduled lease repair using the local release database."""
import argparse
from contextlib import closing
import json
import signal
import sqlite3
import threading
import time

from core.database import open_store
from core.deferred import clock, patrol
from core.errors import DomainError


def arguments():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tenant")
    cli.add_argument("owner")
    cli.add_argument("operation", choices=("run", "claim", "finish"))
    cli.add_argument("--now")
    cli.add_argument("--epoch", type=int)
    cli.add_argument("--lease-ms", default="3000")
    cli.add_argument("--period-ms", default="1000")
    args = cli.parse_args()
    if (args.operation == "run") != (args.now is None):
        cli.error("--now is required for claim and finish")
    if (args.operation == "finish") != (args.epoch is not None):
        cli.error("--epoch applies to finish")
    return args


def transact(db, callback):
    db.execute("BEGIN IMMEDIATE")
    try:
        result = callback()
        db.commit()
        return result
    except BaseException:
        db.rollback()
        raise


def claim(db, args, now, lease_ms):
    return transact(db, lambda: patrol.claim(db, args.tenant, args.owner, now(), lease_ms))


def finish(db, args, now, epoch, period_ms):
    return transact(db, lambda: patrol.finish(db, args.tenant, args.owner, now(), epoch, period_ms))


def emit(result):
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":")), flush=True)


def wall_tick():
    return time.time_ns() // 1_000_000


def database_busy(error):
    return getattr(error, "sqlite_errorcode", 0) & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)


def run(db, args, lease_ms, period_ms):
    stopped = threading.Event()
    def request_stop(_number, _frame):
        stopped.set()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, request_stop)
    db.execute("PRAGMA busy_timeout=100")
    while not stopped.is_set():
        try:
            lease = claim(db, args, wall_tick, lease_ms)
            held_until = int(lease["expires"])
            while not stopped.is_set() and wall_tick() < held_until:
                try:
                    result = finish(db, args, wall_tick, lease["epoch"], period_ms)
                except sqlite3.OperationalError as error:
                    if not database_busy(error):
                        raise
                    stopped.wait(0.025)
                else:
                    emit(result)
                    break
        except DomainError as error:
            if error.code not in ("patrol_busy", "patrol_not_due", "patrol_stale"):
                raise
        except sqlite3.OperationalError as error:
            if not database_busy(error):
                raise
        stopped.wait(min(lease_ms, period_ms, 250) / 1000)


def main():
    args = arguments()
    try:
        lease_ms, period_ms = clock.read(args.lease_ms), clock.read(args.period_ms)
        clock.expiry(0, lease_ms)
        clock.expiry(0, period_ms)
        with closing(open_store()) as db:
            if db.execute("SELECT 1 FROM tenants WHERE tenant=?", (args.tenant,)).fetchone() is None:
                raise DomainError("unknown_tenant", 404)
            if args.operation == "run":
                run(db, args, lease_ms, period_ms)
                return 0
            now = lambda: clock.read(args.now)
            if args.operation == "claim":
                result = claim(db, args, now, lease_ms)
            else:
                result = finish(db, args, now, args.epoch, period_ms)
            emit(result)
    except DomainError as error:
        emit({"error": error.code})
        return 1
    except sqlite3.OperationalError as error:
        if not database_busy(error):
            raise
        emit({"error": "patrol_storage_busy"})
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
