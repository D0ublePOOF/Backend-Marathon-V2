import contextlib
import http.client
import json
import os
import queue
import subprocess
import threading
import urllib.parse


@contextlib.contextmanager
def service(command, **env):
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", env={**os.environ, **env})
    ready = queue.Queue()
    threading.Thread(target=lambda: ready.put(proc.stdout.readline()), daemon=True).start()
    errors = []
    threading.Thread(target=lambda: errors.extend(proc.stderr), daemon=True).start()
    try:
        line = ready.get(timeout=13).strip()
        if not line.startswith("PORT "):
            raise RuntimeError(f"startup failed: {line!r}, {''.join(errors)}")
        port = int(line.split()[1])

        def request(method, path, data=None, form=False, headers=None):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            body = None
            fields = dict(headers or {})
            if data is not None:
                if form:
                    body = urllib.parse.urlencode(data).encode()
                    fields["Content-Type"] = "application/x-www-form-urlencoded"
                else:
                    body = json.dumps(data).encode("utf-8")
                    fields["Content-Type"] = "application/json"
            try:
                conn.request(method, path, body, fields)
                response = conn.getresponse()
                raw = response.read()
                if 300 <= response.status < 400:
                    return response.status, response.getheader("Location")
                if raw and "application/json" not in response.getheader("Content-Type", ""):
                    return response.status, raw.decode("utf-8", errors="replace")
                return response.status, json.loads(raw) if raw else None
            finally:
                conn.close()

        yield request
    finally:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)
