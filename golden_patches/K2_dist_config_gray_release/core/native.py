"""Line-framed bridge for the local cohort calculator."""
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import threading

from .errors import DomainError


class Engine:
    def __enter__(self):
        self.process = None
        self.replies = None
        self.io_threads = ()
        self.requests = None
        return self

    @staticmethod
    def command():
        binary = "cohort.exe" if os.name == "nt" else "cohort"
        return [str(Path(os.environ["ENGINE_DIR"]) / binary)]

    @staticmethod
    def receive(process, replies):
        try:
            for line in process.stdout:
                replies.put(line)
        except (OSError, UnicodeError):
            pass
        finally:
            replies.put(None)

    @staticmethod
    def transmit(process, requests, replies):
        try:
            for frame in iter(requests.get, None):
                process.stdin.write(frame)
                process.stdin.flush()
        except (OSError, UnicodeError, ValueError):
            replies.put(None)

    def start(self):
        try:
            process = subprocess.Popen(self.command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       encoding="utf-8", bufsize=1)
        except OSError as error:
            raise DomainError("engine_unavailable", 503) from error
        replies = Queue()
        requests = Queue()
        self.process, self.requests, self.replies = process, requests, replies
        self.io_threads = (
            threading.Thread(target=self.receive, args=(process, replies), daemon=True),
            threading.Thread(target=self.transmit, args=(process, requests, replies), daemon=True),
        )
        for thread in self.io_threads:
            thread.start()

    def send(self, tokens):
        if self.process is None:
            self.start()
        try:
            self.requests.put("\t".join(tokens) + "\n")
            line = self.replies.get(timeout=1.0)
        except (OSError, Empty) as error:
            self.stop(abort=True)
            raise DomainError("engine_unavailable", 503) from error
        if line is None or not line.endswith("\n"):
            self.stop(abort=True)
            raise DomainError("engine_unavailable", 503)
        return line.rstrip("\r\n").split("\t")

    def call(self, *fields):
        tokens = [str(field) for field in fields]
        if any(any(c in token for c in "\n\r\t") for token in tokens):
            raise ValueError("invalid engine field")
        result = self.send(tokens)
        if result[0] == "ERR":
            raise DomainError("invalid_engine_request", 422)
        if result[0] != "OK" or len(result) < 2:
            self.stop(abort=True)
            raise DomainError("engine_unavailable", 503)
        return result[1:]

    @staticmethod
    def close_input(stream):
        try:
            stream.close()
        except OSError:
            pass

    def stop(self, *, abort=False):
        if self.process is None:
            return
        process = self.process
        requests, threads = self.requests, self.io_threads
        self.process, self.requests, self.replies, self.io_threads = None, None, None, ()
        requests.put(None)
        if abort and process.poll() is None:
            process.kill()
        reader, writer = threads
        writer.join(timeout=0.2)
        if writer.is_alive() and process.poll() is None:
            process.kill()
        if not writer.is_alive():
            self.close_input(process.stdin)
        try:
            process.wait(timeout=0.3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        writer.join(timeout=0.3)
        self.close_input(process.stdin)
        reader.join(timeout=0.3)
        process.stdout.close()

    def __exit__(self, *_):
        self.stop()
