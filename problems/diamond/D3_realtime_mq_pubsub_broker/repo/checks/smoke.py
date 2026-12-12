from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys

def request(database, commands):
    wire = "".join(json.dumps(r) + "\n" for r in commands)
    proc = subprocess.run(["node", "gateway/main.js", str(database)], input=wire,
                          encoding="utf-8", stdout=subprocess.PIPE, check=True, timeout=8,
                          env={**os.environ, "PYTHON": sys.executable})
    return [json.loads(line) for line in proc.stdout.splitlines()]

with TemporaryDirectory() as temp:
    db = Path(temp) / "relay.sqlite"
    results = request(db, [{"op":"subscribe","lane":"A","group":"floor","pattern":"box.#"},
                           {"op":"legacySend","channel":"A","ticket":"m1","subject":"box.in","document":{"kg":12}},
                           {"op":"claim","lane":"A","group":"floor","owner":"day","now":3,"lease":10}])
    assert all(x["ok"] for x in results), results
    item = results[-1]["item"]
    assert item["body"] == {"kg":12} and item["attempt"] == 1, item
    done = request(db, [{"op":"ack","lane":"A","group":"floor","owner":"day","key":"m1","token":item["token"],"now":4},
                        {"op":"report","lane":"A","name":"completed"}])
    assert done[0]["ok"] and done[1]["rows"][0]["key"] == "m1", done
print("SHISHAN_TEST_RESULT: passed=2 failed=0 total=2")
