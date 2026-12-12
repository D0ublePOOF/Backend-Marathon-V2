from pathlib import Path
import subprocess
import pytest

from transport import editions


@pytest.fixture(scope="session")
def classes(tmp_path_factory):
    root = tmp_path_factory.mktemp("classes")
    sources = sorted(str(p) for p in Path("src").rglob("*.java"))
    sources.append(str(Path("__hidden_judge__", "Host.java")))
    # These short-lived JVMs only compile and serve the loopback scenarios once.
    subprocess.run(["javac", "-J-XX:TieredStopAtLevel=1", "-encoding", "UTF-8", "--release", "21", "-d", str(root), *sources],
                   check=True, timeout=12)
    return root


@pytest.fixture(scope="session")
def operator(classes):
    with editions(["java", "-XX:TieredStopAtLevel=1", "-Dsun.net.httpserver.nodelay=true", "-cp", str(classes), "dispatch.Host"]) as spawn:
        yield spawn



import contextlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


@pytest.fixture
def depot(operator):
    seen, scripts = [], {}
    lock = threading.Lock()

    class Sink(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            with lock:
                seen.append(body)
                seq = scripts.get(body["ref"], [204])
                code = seq[min(len(seq), body["attempt"]) - 1] if self.path == "/receive" else 204
            if code is None:
                self.close_connection = True
                return
            self.send_response(code)
            if code == 307:
                self.send_header("Location", "/moved")
            self.end_headers()

        def log_message(self, *args):
            pass

    class Receiver(ThreadingHTTPServer):
        request_queue_size = 64
    with Receiver(("127.0.0.1", 0), Sink) as sink:
        thread = threading.Thread(target=lambda: sink.serve_forever(poll_interval=0.01), daemon=True)
        thread.start()
        try:
            make = operator(sink.server_port)
            def api(path, fields=None):
                return make("GET" if fields is None else "POST", path, fields, form=True)
            yield api, scripts, seen
        finally:
            sink.shutdown()
            thread.join(1)
