import os
import subprocess
import sys
from pathlib import Path

def compile_engine(target):
    target = Path(target).resolve()
    target.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parents[1] / "native" / "main.rs"
    target_name = "cohort.exe" if os.name == "nt" else "cohort"
    subprocess.run(["rustc", "--edition=2021", str(source), "-o", str(target / target_name)],
                   check=True, timeout=15)

if __name__ == "__main__":
    compile_engine(sys.argv[1])
