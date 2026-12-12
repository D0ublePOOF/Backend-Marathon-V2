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

with TemporaryDirectory() as tmp:
    db = Path(tmp) / "shift.sqlite"
    replies = request(db, [{"op":"open","account":"shop","opening":"100"},
                           {"op":"open","account":"bank","opening":"0"},
                           {"op":"legacyPay","payer":"shop","payee":"bank","bill":"daily",
                            "yuan":"0.10","charge":"0.02"},
                           {"op":"balance","account":"shop"}])
    assert all(r["ok"] for r in replies) and replies[-1]["balance"] == "88", replies
    again = request(db, [{"op":"statement","ref":"daily"},{"op":"report","name":"fee_register"}])
    assert len(again[0]["legs"]) == 3 and again[1]["rows"][0]["fee"] == "2", again
print("SHISHAN_TEST_RESULT: passed=2 failed=0 total=2")
