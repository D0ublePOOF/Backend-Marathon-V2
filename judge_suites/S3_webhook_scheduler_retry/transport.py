import contextlib
import http.client
import json
import os
import queue
import subprocess
import threading
import urllib.parse


@contextlib.contextmanager
def editions(command, **env):
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, encoding="utf-8",
                            env={**os.environ, **env})
    ready = queue.Queue()
    errors = []

    def collect_ports():
        for line in proc.stdout:
            ready.put(line.strip())
        ready.put("")

    threading.Thread(target=collect_ports, daemon=True).start()
    threading.Thread(target=lambda: errors.extend(proc.stderr), daemon=True).start()

    def start(config=""):
        config = str(config)
        proc.stdin.write(config + "\n")
        proc.stdin.flush()
        try:
            answer = ready.get(timeout=5)
        except queue.Empty:
            raise AssertionError("HTTP service did not start within five seconds") from None
        if not answer.startswith("PORT "):
            raise AssertionError(f"startup failed: {answer!r}, {''.join(errors)}")
        port = int(answer.split()[1])

        def request(method, path, data=None, form=False, headers=None):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            body = None
            fields = dict(headers or {})
            if data is not None:
                if form:
                    body = urllib.parse.urlencode(data).encode()
                    fields["Content-Type"] = "application/x-www-form-urlencoded"
                else:
                    body = json.dumps(data, ensure_ascii=False).encode()
                    fields["Content-Type"] = "application/json"
            try:
                conn.request(method, path, body, fields)
                response = conn.getresponse()
                raw = response.read()
                if 300 <= response.status < 400:
                    return response.status, response.getheader("Location")
                return response.status, json.loads(raw) if raw else None
            finally:
                conn.close()
        return request

    try:
        yield start
    finally:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)
