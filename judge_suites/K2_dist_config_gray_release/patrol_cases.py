import json
import queue
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor


def run_daemon(s, tenant, stamp):
    moment = time.time_ns() // 1_000_000
    item = {"tenant":tenant,"request":"wall-patrol"}
    status, _ = s.send("scheduleOpen",{**item,"review":"review A","stamp":stamp,"due":str(moment)})
    assert status == 200
    status, _ = s.send("scheduleClaim",{**item,"message":"claim","owner":"first","now":moment,"duration":1})
    assert status == 200
    process = subprocess.Popen([sys.executable,"-B","-m","ops.patrol",tenant,"守夜","run","--period-ms","3600000"],
                               env=s.env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding="utf-8")
    pending = queue.Queue()
    def read_reply():
        pending.put(process.stdout.readline())
    reader = threading.Thread(target=read_reply,daemon=True)
    reader.start()
    try:
        try:
            line = pending.get(timeout=4)
        except queue.Empty:
            raise AssertionError("patrol daemon did not respond in four seconds") from None
        assert line, "patrol process closed its output"
        receipt = json.loads(line)
        assert receipt["epoch"] == 1 and receipt["expired"] == [item["request"]], receipt
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=2)
    return receipt


def patrol_command(s, tenant, owner, command, now, epoch=None, period="1000"):
    args = [sys.executable,"-B","-m","ops.patrol",tenant,owner,command,"--now",str(now),
            "--lease-ms","3","--period-ms",period]
    if epoch is not None:
        args.extend(("--epoch",str(epoch)))
    p = subprocess.run(args,env=s.env,capture_output=True,encoding="utf-8",timeout=4)
    assert p.stdout.strip(), p.stderr
    return p.returncode,json.loads(p.stdout)
