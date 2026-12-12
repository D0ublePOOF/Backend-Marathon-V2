from http.client import HTTPConnection
import json
import os
from queue import Queue
import subprocess
import sys
from threading import Thread

from serve import compile_desk


def test_single_stage_approval_and_archive(tmp_path):
    compile_desk(tmp_path)
    child = subprocess.Popen(["java","-Dfile.encoding=UTF-8","-cp",str(tmp_path),"office.Server"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8",
                             env=os.environ | {"WORKFLOW_PYTHON":sys.executable})
    ready = Queue()
    Thread(target=lambda: ready.put(child.stdout.readline()), daemon=True).start()
    try:
        port = json.loads(ready.get(timeout=4))["port"]
        def call(path, body=None):
            conn = HTTPConnection("127.0.0.1",port,timeout=3)
            try:
                conn.request("POST" if body is not None else "GET", path,
                             json.dumps(body).encode() if body is not None else None,
                             {"Content-Type":"application/json"})
                reply = conn.getresponse()
                assert reply.status in (200, 201)
                return json.loads(reply.read())
            finally:
                conn.close()
        card = {"required_fields":["reason"],"nodes":[{"name":"mgr","mode":"ANY","approvers":["alice"]}]}
        assert call("/api/templates/leave/versions",card)["version"] == 1
        case = call("/api/instances",{"template_code":"leave","form_data":{"reason":"trip"}})
        path = "/api/instances/" + str(case["id"])
        assert call(path + "/decide",{"approver":"alice","decision":"approve"})["status"] == "approved"
        assert call(path + "/reports/desk")["label"] == "FILED"
    finally:
        child.stdin.close()
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=2)
        child.stdout.close()
