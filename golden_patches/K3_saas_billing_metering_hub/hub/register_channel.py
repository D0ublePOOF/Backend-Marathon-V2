import json
import os
import queue
import subprocess
import threading


class RegisterInputError(Exception):
    pass


class Register:
    DEADLINE = 1.0
    MAX_RESULT = 2**63 - 1

    def __init__(self):
        self.child = None
        self.reader = None
        self.writer = None
        self.sequence = 0

    def _start(self):
        self.child = subprocess.Popen([os.environ["BILLING_REGISTER"], "--stream"],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                      text=True, encoding="ascii", bufsize=1)
        self.responses = queue.Queue()
        self.requests = queue.Queue()
        self.reader = threading.Thread(target=self._read, args=(self.child.stdout, self.responses), daemon=True)
        self.writer = threading.Thread(target=self._write,
                                       args=(self.child.stdin, self.requests, self.responses), daemon=True)
        self.reader.start()
        self.writer.start()

    @staticmethod
    def _read(stream, responses):
        try:
            for line in stream:
                responses.put(line.rstrip("\r\n"))
        finally:
            responses.put(None)

    @staticmethod
    def _write(stream, requests, responses):
        while (request := requests.get()) is not None:
            try:
                stream.write(request)
                stream.flush()
            except (OSError, ValueError):
                responses.put(None)
                break

    def calendar(self, payload):
        return self.call("calendar\n" + payload)

    def call(self, frame):
        for attempt in range(2):
            if self.child is None or self.child.poll() is not None:
                self.close()
                self._start()
            try:
                return self._exchange(frame)
            except (queue.Empty, OSError, ValueError, RuntimeError):
                self.close()
                if attempt:
                    raise RuntimeError("billing register response") from None
        raise RuntimeError("billing register unavailable")

    def _exchange(self, frame):
        self.sequence += 1
        serial = str(self.sequence)
        first, *rows = frame.splitlines()
        if first in {"review", "seal"}:
            clean = [row for row in rows if row]
            request = f"{serial} {first} {len(clean)}\n" + "".join(row + "\n" for row in clean)
        elif first == "calendar":
            request = f"{serial} calendar {rows[0]}\n"
        else:
            request = f"{serial} quote {first}\n"
        self.requests.put(request)
        response = self.responses.get(timeout=self.DEADLINE)
        if response is None:
            raise RuntimeError("billing register stopped")
        observed, status, result = response.split(" ", 2)
        if observed != serial or status not in ("OK", "ERR"):
            raise ValueError("billing register frame")
        if status == "ERR":
            if result == "overflow":
                raise OverflowError("billing register amount")
            raise RegisterInputError("billing register input")
        if first == "calendar":
            return json.loads(result)
        amount = int(result)
        if not 0 <= amount <= self.MAX_RESULT:
            raise RuntimeError("billing register range")
        return amount

    def close(self):
        if self.child is None:
            return
        child, self.child = self.child, None
        self.requests.put(None)
        if child.poll() is None:
            child.kill()
        child.wait(timeout=2)
        self.reader.join(timeout=1)
        self.writer.join(timeout=1)
        child.stdout.close()
        child.stdin.close()
