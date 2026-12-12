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

def result_for(case, target):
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
    with TemporaryDirectory(prefix="relay_case_") as folder:
        return result_for(case, Path(folder) / "queue.sqlite")


def run(cases, independent, contention):
    from checkpoint_cases import CheckpointSession, OWN_GATEWAY
    print("SHISHAN_CASE_TRACKING", flush=True)
    counts = {"PASS":0, "FAIL":0, "ERROR":0}
    def record(case, outcome):
        status, detail = outcome
        counts[status] += 1
        sys.stdout.write(f"{status} {case.__name__}{detail}\n")
        sys.stdout.flush()

    pooled = set(independent) - OWN_GATEWAY
    # Time-bounded races run alone. Every interoperability or restart case
    # keeps a physical database of its own even when their processes overlap.
    for case in contention:
        record(case, isolated(case))
    quiet = [case for case in cases if case not in pooled and case not in contention]
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending = {pool.submit(isolated, case): case for case in quiet}
        for future in as_completed(pending):
            record(pending[future], future.result())

    # Single-station scenarios can use one ordinary gateway; the lane is an
    # application-level isolation boundary. Sequence numbers are global by design.
    with TemporaryDirectory(prefix="relay_checkpoint_") as folder:
        with Client(Path(folder)/"queue.sqlite") as gateway:
            for index,case in enumerate(independent):
                if case in pooled:
                    record(case,result_for(case,CheckpointSession(gateway,f"shift-{index}/")))

    failed = counts["FAIL"] + counts["ERROR"]
    print(f"SHISHAN_TEST_RESULT: passed={counts['PASS']} failed={failed} total={len(cases)}", flush=True)
    return 2 if counts["ERROR"] else int(bool(failed))
