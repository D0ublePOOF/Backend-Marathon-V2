"""Launch the kiosk and reconciliation gateways on one local store."""
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import http.client
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path

def compile_engine(target):
    source = Path.cwd() / "native" / "main.rs"
    exe = Path(target) / ("cohort.exe" if os.name == "nt" else "cohort")
    subprocess.run(["rustc", "--edition=2021", str(source), "-o", str(exe)], check=True, timeout=15)

ROOT = Path(__file__).resolve().parents[1]

class Gateway:
    def __init__(self, env):
        self.connections = queue.LifoQueue()
        # Crashing the downstream calculator is a test input. Its application's stderr
        # must stay separate from the judge's own exceptions.
        self.diagnostics = tempfile.TemporaryFile()
        try:
            self.process = subprocess.Popen(["node", "gateway/main.js"], cwd=ROOT, env=env,
                                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=self.diagnostics, encoding="utf-8")
        except BaseException:
            self.diagnostics.close()
            raise
        ready = queue.Queue()
        threading.Thread(target=lambda: ready.put(self.process.stdout.readline()), daemon=True).start()
        try:
            port = json.loads(ready.get(timeout=4))["port"]
            self.port = port
            self.endpoint = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(self.endpoint + "/health", timeout=4) as response:
                assert json.load(response)["ready"]
        except BaseException as error:
            diagnostic = self.close()
            if diagnostic:
                raise RuntimeError(f"gateway startup failed: {diagnostic}") from error
            raise

    def call(self, action, body, version="v3"):
        try:
            last_used, conn = self.connections.get_nowait()
        except queue.Empty:
            conn = None
        else:
            if time.monotonic() - last_used > 2:
                conn.close()
                conn = None
        if conn is None:
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3.5)
        try:
            conn.request("POST", f"/{version}/{action}", body=json.dumps(body).encode(),
                         headers={"Content-Type": "application/json"})
            reply = conn.getresponse()
            result = reply.status, json.loads(reply.read())
            if not reply.will_close:
                self.connections.put((time.monotonic(), conn))
                conn = None
            return result
        finally:
            if conn is not None:
                conn.close()

    def close(self):
        while not self.connections.empty():
            self.connections.get_nowait()[1].close()
        try:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        finally:
            self.process.stdout.close()
            size = self.diagnostics.seek(0, os.SEEK_END)
            self.diagnostics.seek(max(0, size - 1800))
            diagnostic = self.diagnostics.read().decode("utf-8", errors="replace").strip()
            self.diagnostics.close()
        return diagnostic

class Cluster:
    def __init__(self, engine_dir=None):
        self.engine_dir = engine_dir

    def __enter__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="counter_service_")
        self.gates = []
        try:
            if self.engine_dir is None:
                compile_engine(self.temp.name)
            self.env = dict(os.environ, ENGINE_DIR=self.engine_dir or self.temp.name, PYTHON_EXE=sys.executable, PORT="0",
                            PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                            SERVICE_DB=str(Path(self.temp.name) / "journal.sqlite"))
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
