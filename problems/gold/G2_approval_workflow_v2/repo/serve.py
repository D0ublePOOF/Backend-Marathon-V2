"""Start the local approval desk with a private Java class directory."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def compile_desk(classes):
    sources = sorted(str(p) for p in Path("src").rglob("*.java"))
    subprocess.run(["javac","--release","21","-encoding","UTF-8","-proc:none","-d",str(classes),*sources],
                   check=True, timeout=15)


def serve(classes):
    command = ["java","-Dfile.encoding=UTF-8","-cp",str(classes),"office.Server"]
    return subprocess.call(command, env=os.environ | {"WORKFLOW_PYTHON": sys.executable})


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="workflow-desk-") as classes:
        compile_desk(classes)
        sys.exit(serve(classes))
