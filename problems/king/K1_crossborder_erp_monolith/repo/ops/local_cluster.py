"""Launch the kiosk and reconciliation gateways on one local store."""
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path

from .build import compile_engine

ROOT = Path(__file__).resolve().parents[1]

class Gateway:
    def __init__(self, env):
        self.process = subprocess.Popen(["node", "gateway/main.js"], cwd=ROOT, env=env,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8")
        ready = queue.Queue()
        threading.Thread(target=lambda: ready.put(self.process.stdout.readline()), daemon=True).start()
        try:
            try:
                announcement = ready.get(timeout=12)
            except queue.Empty as exc:
                raise TimeoutError("Gateway did not announce its listening port within 12 s") from exc
            if not announcement:
                raise RuntimeError(f"Gateway exited during startup (status {self.process.poll()})")
            port = json.loads(announcement)["port"]
            self.endpoint = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(self.endpoint + "/health", timeout=12) as response:
                assert json.load(response)["ready"]
        except BaseException:
            self.close()
            raise

    def call(self, action, body, version="v3"):
        request = urllib.request.Request(f"{self.endpoint}/{version}/{action}",
                                         data=json.dumps(body).encode(), method="POST",
                                         headers={"Content-Type": "application/json", "Connection": "close"})
        try:
            reply = urllib.request.urlopen(request, timeout=3.5)
        except urllib.error.HTTPError as error:
            reply = error
        with reply:
            return reply.status, json.load(reply)

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()

class Cluster:
    def __enter__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="counter_service_")
        self.gates = []
        try:
            compile_engine(self.temp.name)
            self.env = dict(os.environ, ENGINE_DIR=self.temp.name, PYTHON_EXE=sys.executable, PORT="0",
                            PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                            SERVICE_DB=str(Path(self.temp.name) / "journal.sqlite"))
            if not self.env.get("NODE_PATH"):
                for parent in ROOT.parents:
                    modules = parent / "shared_node_modules" / "node_modules"
                    if (modules / "express" / "package.json").is_file():
                        self.env["NODE_PATH"] = str(modules)
                        break
            with ThreadPoolExecutor(max_workers=2) as launch:
                starts = [launch.submit(Gateway, self.env) for _ in range(2)]
            errors = []
            for start in starts:
                try:
                    self.gates.append(start.result())
                except Exception as error:
                    errors.append(error)
            if errors:
                raise errors[0]
            return self
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *_):
        for gate in self.gates:
            gate.close()
        self.temp.cleanup()

    def restart(self, station=0):
        self.gates[station].close()
        self.gates[station] = Gateway(self.env)

    def send(self, action, body, version="v3", station=0):
        return self.gates[station].call(action, body, version)

    def simultaneous(self, calls):
        pool = ThreadPoolExecutor(max_workers=min(len(calls), 12))
        futures = [pool.submit(self.send, *call) for call in calls]
        try:
            _, pending = wait(futures, timeout=4)
            if pending:
                raise TimeoutError("simultaneous commands exceeded 4 s")
            return [future.result() for future in futures]
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
