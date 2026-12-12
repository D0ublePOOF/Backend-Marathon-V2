from concurrent.futures import ThreadPoolExecutor, as_completed, wait
from contextlib import contextmanager
from pathlib import Path
from queue import Empty, Queue
from tempfile import TemporaryDirectory
from threading import Thread
import json
import os
import subprocess
import sys
import traceback

class Reply(dict):
    def __init__(self, data, operation):
        super().__init__(data)
        self.operation = operation


class Client:
    def __init__(self, db):
        self.p = subprocess.Popen(["node", "gateway/main.js", str(db)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, encoding="utf-8", bufsize=1,
                                  env={**os.environ, "PYTHON": sys.executable})
        self.replies = Queue()
        self.reader = Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        for line in self.p.stdout:
            self.replies.put(line)
        self.replies.put(None)

    def call(self, op, **fields):
        self.p.stdin.write(json.dumps({"op": op, **fields}, ensure_ascii=True) + "\n")
        self.p.stdin.flush()
        try:
            raw = self.replies.get(timeout=4.2)
        except Empty as err:
            raise TimeoutError("No reply within 4.2 seconds") from err
        if raw is None:
            raise RuntimeError(f"Service exited with {self.p.poll()}")
        data = json.loads(raw)
        return Reply(data, op) if isinstance(data, dict) else data

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=1)
        except (BrokenPipeError, subprocess.TimeoutExpired):
            self.p.kill()
            self.p.wait(timeout=1)
        finally:
            self.reader.join(timeout=0.5)
            self.p.stdout.close()

def same(actual, expected, operation="", public_path=()):
    if not operation:
        operation = getattr(actual, "operation", "") or getattr(expected, "operation", "")
    assert actual == expected, f"expected {expected!r}; received {actual!r}"


def accepted(reply):
    operation = getattr(reply, "operation", "")
    if reply.get("ok") is not True:
        if reply.get("code") is not None:
            same(reply["code"], None, operation, ("code",))
        same(reply.get("ok"), True, operation, ("ok",))
    return reply


def burst(calls):
    from threading import Barrier
    start = Barrier(len(calls))
    def gated(call):
        start.wait(timeout=1.5)
        return call()
    pool = ThreadPoolExecutor(max_workers=len(calls))
    futures = [pool.submit(gated, call) for call in calls]
    try:
        done, unfinished = wait(futures, timeout=4.5)
        if unfinished:
            raise TimeoutError(f"contention exceeded 4.5 seconds ({len(done)} completed)")
        return [f.result() for f in futures]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

def outcome(case, target):
    sys.stdout.write(f"START {case.__name__}\n")
    sys.stdout.flush()
    try:
        case(target)
    except AssertionError as exc:
        return "FAIL", f" AssertionError: {exc}"
    except Exception as exc:
        return "ERROR", f" {type(exc).__name__}\n" + traceback.format_exc()
    return "PASS", ""


def isolated(case):
    with TemporaryDirectory(prefix="clearing_case_") as temp:
        return outcome(case, Path(temp) / "book.sqlite")


def run(cases, independent, contention):
    from account_cases import FROZEN_VIEWS, ledger
    print("SHISHAN_CASE_TRACKING", flush=True)
    counts = {"PASS":0,"FAIL":0,"ERROR":0,"BLOCKED":0}
    def record(case, result):
        status, detail = result
        counts[status] += 1
        sys.stdout.write(f"{status} {case.__name__}{detail}\n")
        sys.stdout.flush()

    def run_parallel(cases):
        with ThreadPoolExecutor(max_workers=3) as pool:
            pending = {pool.submit(isolated, case): case for case in cases}
            for future in as_completed(pending):
                record(pending[future], future.result())

    extras = set(independent)
    for case in contention:
        record(case, isolated(case))

    quiet = [case for case in cases if case not in extras and case not in contention]
    run_parallel(quiet)

    # These reports read the same immutable close. Make it once by posting
    # payments and a reversal through the public gateway.
    pending_views = [case for case in independent if case in FROZEN_VIEWS]
    setup_error = False
    try:
        with TemporaryDirectory(prefix="turnover_view_") as temp:
            with Client(Path(temp)/"book.sqlite") as gateway:
                prepared = outcome(ledger,gateway)
                setup_error = prepared[0] == "ERROR"
                while pending_views:
                    case = pending_views.pop(0)
                    record(case, outcome(case,gateway) if prepared[0]=="PASS" else ("BLOCKED", prepared[1]))
    except Exception as exc:
        setup_error = True
        for case in pending_views:
            record(case, ("BLOCKED", f" {type(exc).__name__}"))

    writers = [case for case in independent if case not in FROZEN_VIEWS]
    run_parallel(writers)
    failed = counts["FAIL"] + counts["ERROR"] + counts["BLOCKED"]
    print(f"SHISHAN_TEST_RESULT: passed={counts['PASS']} failed={failed} total={len(cases)}",flush=True)
    return 2 if counts["ERROR"] or setup_error else int(bool(failed))
