import os
import subprocess
import tempfile
import threading
from pathlib import Path

_root = Path(__file__).resolve().parents[2] / "native"
_lock = threading.Lock()
_workspace = None


def executable():
    global _workspace
    with _lock:
        if _workspace is None:
            work = tempfile.TemporaryDirectory(prefix="retail_register_")
            binary = Path(work.name) / ("register.exe" if os.name == "nt" else "register")
            subprocess.run(["gcc", "-std=c11", "-O2", str(_root / "register.c"),
                            str(_root / "percentage.c"), str(_root / "rounding.c"),
                            "-o", str(binary)], check=True, timeout=10)
            _workspace = work, binary
        return _workspace[1]
