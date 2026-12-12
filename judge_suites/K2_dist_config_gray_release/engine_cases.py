"""Observe only the child processes of the local gateways under test."""
import ctypes
from contextlib import contextmanager
import os
from pathlib import Path
import signal
import time


def relation():
    if os.name != "nt":
        for path in Path("/proc").glob("[0-9]*/stat"):
            try:
                name_and_tail = path.read_text(encoding="utf-8",errors="replace").split(") ",1)
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            yield int(path.parent.name), int(name_and_tail[1].split()[1]), name_and_tail[0].split("(",1)[1]
        return
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    class Row(ctypes.Structure):
        _fields_ = [("size",wintypes.DWORD),("use",wintypes.DWORD),("pid",wintypes.DWORD),
                    ("heap",ctypes.c_size_t),("module",wintypes.DWORD),("threads",wintypes.DWORD),
                    ("parent",wintypes.DWORD),("priority",wintypes.LONG),("flags",wintypes.DWORD),
                    ("name",wintypes.WCHAR*260)]
    kernel.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD,wintypes.DWORD)
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.Process32FirstW.argtypes = (wintypes.HANDLE,ctypes.POINTER(Row))
    kernel.Process32NextW.argtypes = (wintypes.HANDLE,ctypes.POINTER(Row))
    handle = kernel.CreateToolhelp32Snapshot(2,0)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        row = Row()
        row.size = ctypes.sizeof(Row)
        valid = kernel.Process32FirstW(handle,ctypes.byref(row))
        while valid:
            yield row.pid,row.parent,row.name.lower()
            valid = kernel.Process32NextW(handle,ctypes.byref(row))
    finally:
        kernel.CloseHandle(handle)


def find_engine(gateway):
    processes = list(relation())
    workers = {pid for pid,parent,name in processes if parent==gateway and name.startswith("python")}
    engines = [pid for pid,parent,name in processes if parent in workers and name in ("cohort","cohort.exe")]
    assert len(engines) == 1, (gateway,workers,engines)
    return engines[0]


def restart_calculator(s, tenant, ticket, body):
    gateway = s.gates[0].process.pid
    dead = find_engine(gateway)
    os.kill(dead, signal.SIGTERM if os.name == "nt" else signal.SIGKILL)
    before = s.send("scheduleView",{"tenant":tenant,"request":ticket},station=1)
    assert before[0] == 200 and before[1]["state"] == "leased", before
    assert s.send("scheduleCommit",body,station=0) == (503,{"error":"engine_unavailable"})
    assert s.send("scheduleView",{"tenant":tenant,"request":ticket},station=1) == before
    assert s.send("plan",{"tenant":tenant},station=0)[1]["generation"] == body["expect"]
    return dead


@contextmanager
def suspend_process(pid):
    if os.name != "nt":
        os.kill(pid, signal.SIGSTOP)
        try:
            yield
        finally:
            try:
                os.kill(pid, signal.SIGCONT)
            except ProcessLookupError:
                pass
        return
    from ctypes import wintypes
    kernel, system = ctypes.WinDLL("kernel32",use_last_error=True), ctypes.WinDLL("ntdll")
    kernel.OpenProcess.argtypes = (wintypes.DWORD,wintypes.BOOL,wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    system.NtSuspendProcess.argtypes = system.NtResumeProcess.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(0x0800,False,pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        assert system.NtSuspendProcess(handle) == 0, "could not suspend the local engine"
        yield
    finally:
        system.NtResumeProcess(handle)
        kernel.CloseHandle(handle)


def assert_pipe_deadline(s, tenant):
    gateway = s.gates[0].process.pid
    # A request above both Windows and Linux stdin pipe capacities is created by
    # the real impact path. The request is sent only to the local native child.
    roster = ["春"*48 + str(i) for i in range(40)]
    assert s.send("sampleStage",{"tenant":tenant,"request":"large sample","target":1,"weight":9999,"roster":roster})[0] == 200
    code, sample = s.send("sampleView",{"tenant":tenant,"sample":"large sample"})
    assert code == 200
    body = {"tenant":tenant,"request":"large review","sample":"large sample","checkpoint":"history-park",
            "source":3,"witness":sample["witness"],"environment":"production","application":"till"}
    child = find_engine(gateway)
    start = time.monotonic()
    with suspend_process(child):
        try:
            response = s.send("impactReview",body,station=0)
        except TimeoutError as error:
            raise AssertionError("impactReview did not return engine_unavailable before the gateway deadline") from error
        assert response == (503,{"error":"engine_unavailable"}), response
    assert time.monotonic()-start < 3
    assert s.send("impactView",{"tenant":tenant,"request":"large review"},station=1) == (404,{"error":"unknown_review"})
    assert s.send("impactReview",body,station=0)[0] == 200
    assert find_engine(gateway) != child
