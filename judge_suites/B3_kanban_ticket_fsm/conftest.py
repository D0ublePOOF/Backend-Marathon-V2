from pathlib import Path
import subprocess
import pytest

from transport import editions


@pytest.fixture(scope="session")
def classes(tmp_path_factory):
    root = tmp_path_factory.mktemp("classes")
    sources = sorted(str(p) for p in Path("src").rglob("*.java"))
    sources.append(str(Path("__hidden_judge__", "Host.java")))
    subprocess.run(["javac", "-encoding", "UTF-8", "--release", "21", "-d", str(root), *sources],
                   check=True, timeout=12)
    return root


@pytest.fixture(scope="session")
def operator(classes):
    with editions(["java", "-cp", str(classes), "board.Host"]) as spawn:
        yield spawn


@pytest.fixture
def api(operator):
    request = operator()
    return lambda op, packet=None: request("GET" if packet is None else "POST", op, packet, form=True)
