"""Problem catalog loader and SHA-256 read-only integrity verifier."""

from __future__ import annotations

from functools import lru_cache
import hashlib
import json
from pathlib import Path, PureWindowsPath

from arena.config import MANIFEST_PATH, PROBLEMS_DIR, TIER_META, TIER_ORDER
from arena.models import ProblemSpec

IGNORE_DIRS = {"__pycache__", ".pytest_cache", ".npm-cache", ".git", "node_modules", ".venv", "venv", "target", "build", "bin", "obj"}
IGNORE_SUFFIXES = {".pyc", ".pyo", ".db", ".sqlite", ".sqlite3", ".log", ".class", ".o", ".exe", ".dll", ".so"}

# SQLite sidecars belong to the database that created them. Reading a live journal
# on Windows can also contend with the contestant's own transaction.
IGNORE_SUFFIXES.update(f"{suffix}-{kind}" for suffix in (".db", ".sqlite", ".sqlite3")
                       for kind in ("journal", "wal", "shm"))


def iter_repo_files(repo_dir: Path) -> list[Path]:
    """Return sorted relative file paths in a repo directory, ignoring caches."""
    files: list[Path] = []
    if not repo_dir.exists():
        return files
    for path in sorted(repo_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(repo_dir)
        if any(part in IGNORE_DIRS for part in rel.parts):
            continue
        if path.suffix.lower() in IGNORE_SUFFIXES:
            continue
        files.append(rel)
    # Freeze V2 Windows component order for independent digest checks on other hosts.
    return sorted(files,key=lambda item: PureWindowsPath(*item.parts))


def compute_dir_sha256(repo_dir: Path) -> tuple[str, int]:
    """Deterministic SHA-256 digest of all source files inside repo_dir."""
    hasher = hashlib.sha256()
    files = iter_repo_files(repo_dir)
    for rel in files:
        norm = rel.as_posix()
        hasher.update(norm.encode("utf-8"))
        hasher.update(b"\x00")
        data = (repo_dir / rel).read_bytes().replace(b"\r\n", b"\n")
        hasher.update(data)
        hasher.update(b"\x00")
    return hasher.hexdigest(), len(files)


def _metadata_files():
    for tier in TIER_ORDER:
        tier_dir = PROBLEMS_DIR / tier
        if not tier_dir.exists():
            continue
        for pdir in sorted(tier_dir.iterdir()):
            meta_file = pdir / "problem.json"
            if meta_file.is_file():
                yield tier, meta_file


def _load_problem(tier: str, meta_file: Path) -> ProblemSpec:
    raw = json.loads(meta_file.read_text(encoding="utf-8"))
    repo_dir = meta_file.parent / "repo"
    digest, fcount = compute_dir_sha256(repo_dir)
    raw.update(tier=tier, tier_zh=TIER_META[tier]["name_zh"], repo_dir=str(repo_dir),
               repo_sha256=digest, file_count=fcount)
    return ProblemSpec(**raw)


def _problem_order(problem: ProblemSpec) -> tuple[int, int, str]:
    return TIER_META[problem.tier]["order"], problem.order_index, problem.id


def load_all_problems() -> list[ProblemSpec]:
    """Discover all problems and compute fresh repository fingerprints."""
    return sorted((_load_problem(tier, path) for tier, path in _metadata_files()), key=_problem_order)


def _file_revision(path: Path) -> tuple[int, int]:
    info = path.stat()
    return info.st_mtime_ns, info.st_size


@lru_cache(maxsize=64)
def _cached_problem(tier: str, path: Path, revision: tuple[int, int], manifest_revision: tuple[int, int]):
    return _load_problem(tier, path)


def load_catalog_metadata() -> list[ProblemSpec]:
    """Reuse catalog snapshots for display and selection until metadata or manifest changes."""
    manifest_revision = _file_revision(MANIFEST_PATH) if MANIFEST_PATH.exists() else (0, 0)
    return sorted(
        (_cached_problem(tier, path, _file_revision(path), manifest_revision) for tier, path in _metadata_files()),
        key=_problem_order,
    )


def get_problem_by_id(problem_id: str) -> ProblemSpec | None:
    return next((p for p in load_catalog_metadata() if p.id == problem_id or p.code.upper() == problem_id.upper()), None)


def save_integrity_manifest(problems: list[ProblemSpec] | None = None) -> dict[str, str]:
    """Persist baseline SHA-256 fingerprints of all original problem repositories."""
    probs = problems if problems is not None else load_all_problems()
    manifest = {p.id: p.repo_sha256 for p in probs}
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def verify_original_integrity(problem_id: str, expected_sha256: str | None = None) -> tuple[bool, str, str]:
    """Verify original problem repo in problems/ has not been modified."""
    prob = get_problem_by_id(problem_id)
    if not prob:
        return False, "", "problem_not_found"
    current_sha, _ = compute_dir_sha256(Path(prob.repo_dir))
    target_sha = expected_sha256
    if not target_sha and MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        target_sha = manifest.get(prob.id)
    if not target_sha:
        return False, current_sha, "missing_manifest_entry"
    return current_sha == target_sha, current_sha, target_sha


def verify_catalog_integrity() -> list[tuple[ProblemSpec, bool, str]]:
    expected = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}
    checks = []
    for problem in load_all_problems():
        target = expected.get(problem.id, "")
        checks.append((problem, problem.repo_sha256 == target, target))
    return checks
