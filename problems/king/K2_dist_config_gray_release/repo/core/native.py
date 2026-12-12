"""Line-framed bridge for the local cohort calculator."""
import os
import subprocess
from pathlib import Path

from .errors import DomainError

class Engine:
    def __enter__(self):
        self.process = subprocess.Popen(self.command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        encoding="utf-8", bufsize=1)
        return self

    @staticmethod
    def command():
        binary = "cohort.exe" if os.name == "nt" else "cohort"
        return [str(Path(os.environ["ENGINE_DIR"]) / binary)]

    def call(self, *fields):
        tokens = [str(field) for field in fields]
        if any(any(c in token for c in "\n\r\t") for token in tokens):
            raise ValueError("invalid engine field")
        self.process.stdin.write("\t".join(tokens) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError("engine closed its output")
        result = line.rstrip("\r\n").split("\t")
        if result[0] != "OK":
            raise DomainError("invalid_engine_request", 422)
        return result[1:]

    def __exit__(self, *_):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()
