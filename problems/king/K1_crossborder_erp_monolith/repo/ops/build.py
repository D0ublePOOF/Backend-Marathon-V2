import subprocess
import sys
from pathlib import Path

def compile_engine(target):
    target = Path(target).resolve()
    target.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parents[1] / "native"
    subprocess.run(["javac", "-encoding", "UTF-8", "-d", str(target),
                    *map(str, sorted(source.glob("*.java")))], check=True, timeout=12)

if __name__ == "__main__":
    compile_engine(sys.argv[1])
