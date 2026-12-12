"""Run scheduled lease repair using the local release database."""
import argparse
from contextlib import closing
import json
import os
import sqlite3
import sys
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
    return cli.parse_args()


def transact(db, callback):
    db.execute("BEGIN IMMEDIATE")
    try:
        result = callback()
    except BaseException:
        db.rollback()
        raise
    db.commit()
    return result


def claim(db, args, now):
    return transact(db, lambda: patrol.claim(db, args.tenant, args.owner, now, clock.read(args.lease_ms)))


def finish(db, args, now, epoch):
    return transact(db, lambda: patrol.finish(db, args.tenant, args.owner, now, epoch, clock.read(args.period_ms)))


def emit(result):
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")), flush=True)


def run(db, args):
    now = lambda: int(time.time() * 1000)
    while True:
        try:
            lease = claim(db, args, now())
            emit(finish(db, args, now(), lease["epoch"]))
        except DomainError as error:
            if error.code not in ("patrol_busy", "patrol_not_due"):
                raise
        time.sleep(int(args.period_ms) / 1000)


def main():
    args = arguments()
    try:
        with closing(open_store()) as db:
            if args.operation == "run":
                run(db, args)
                return 0
            now = clock.read(args.now)
            result = claim(db, args, now) if args.operation == "claim" else finish(db, args, now, args.epoch)
            emit(result)
    except (ValueError, TypeError, sqlite3.Error) as error:
        emit({"error": "invalid_patrol_request", "message": str(error)})
        return 1
    except DomainError as error:
        emit({"error": error.code})
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
