import queue
import threading
import time


def burst(actions, seconds=4):
    gate = threading.Event()
    replies = queue.Queue()

    def run(index, action):
        try:
            gate.wait(seconds)
            replies.put((index, action(), None))
        except BaseException as exc:
            replies.put((index, None, exc))

    for index, action in enumerate(actions):
        threading.Thread(target=run, args=(index, action), daemon=True).start()
    deadline = time.monotonic() + seconds
    gate.set()
    result = [None] * len(actions)
    for _ in actions:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AssertionError("parallel requests exceeded their deadline")
        try:
            index, reply, exc = replies.get(timeout=remaining)
        except queue.Empty:
            raise AssertionError("parallel requests exceeded their deadline") from None
        if exc is not None:
            raise exc
        result[index] = reply
    return result
