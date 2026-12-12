"""Isolated sandbox manager and automatic temp_results archiver.

Guarantees:
1. Original problems under `problems/` are NEVER modified.
2. Each problem runs in its own isolated workspace in `runtime_sandboxes/`.
3. Once a contestant finishes repairing an attempt, the full repaired project,
   unified diff, and attempt metadata are automatically saved into another
   dedicated temporary folder: `temp_results/<run_id>/<contestant>/<problem>/attempt_<n>/`.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import stat
import time
import uuid
from pathlib import Path
from typing import Any

from arena.access_guard import check_workspace_path, check_workspace_tree
from arena.catalog import IGNORE_DIRS, IGNORE_SUFFIXES, iter_repo_files
from arena.config import GOLDEN_PATCHES_DIR, SANDBOXES_DIR, TEMP_RESULTS_DIR
from arena.models import DiffStats, ProblemSpec


def _on_rm_error(func, path, _exc_info) -> None:
    try:
        info = os.lstat(path)
        if not (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or (stat.S_ISREG(info.st_mode) and info.st_nlink > 1)):
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        func(path)
    except OSError:
        pass


def _safe_rmtree(path: Path, retries: int = 5) -> bool:
    if os.name == "nt":
        # Keep the exact entry names that scandir returns, including trailing spaces.
        absolute = str(path.absolute())
        if not absolute.startswith("\\\\?\\"):
            if absolute.startswith("\\\\"):
                absolute = "\\\\?\\UNC\\" + absolute[2:]
            else:
                absolute = "\\\\?\\" + absolute
        path = Path(absolute)
    if not path.exists():
        return True
    for i in range(retries):
        shutil.rmtree(path, onerror=_on_rm_error)
        if not path.exists():
            return True
        time.sleep(0.15 * (i + 1))
    return not path.exists()


def remove_workspace_copy(path: Path, root: Path) -> bool:
    try:
        if not path.parent.resolve().is_relative_to(root):
            return False
        entry = path.lstat()
        if stat.S_ISLNK(entry.st_mode):
            path.unlink(missing_ok=True)
            return True
        if getattr(entry, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            path.rmdir()
            return True
        if not path.resolve().is_relative_to(root):
            return False
        if stat.S_ISDIR(entry.st_mode):
            return _safe_rmtree(path, retries=2)
        path.unlink()
        return True
    except FileNotFoundError:
        return True
    except OSError:
        return False


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_\-\u4e00-\u9fff]+", "_", text.strip())
    return cleaned.strip("_")[:60] or "contestant"


def _ignore_copy(_directory: str, names: list[str]) -> set[str]:
    ignored: set[str] = set()
    for n in names:
        if n in IGNORE_DIRS:
            ignored.add(n)
        elif any(n.lower().endswith(suf) for suf in IGNORE_SUFFIXES):
            ignored.add(n)
    return ignored


def create_problem_sandbox(run_id: str, problem: ProblemSpec) -> Path:
    """Clone original untouched repo into a fresh isolated working directory."""
    sandbox_dir = SANDBOXES_DIR / run_id / problem.id
    if sandbox_dir.exists():
        shutil.rmtree(sandbox_dir, ignore_errors=True)
    sandbox_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(Path(problem.repo_dir), sandbox_dir, ignore=_ignore_copy)
    return sandbox_dir


def _file_diff(original: Path, repaired: Path, rel: str) -> tuple[int, int, str]:
    def lines(path: Path) -> list[str]:
        return path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True) if path.is_file() else []

    before, after = lines(original), lines(repaired)
    diff = list(difflib.unified_diff(
        before, after,
        fromfile=f"a/{rel}" if original.is_file() else "/dev/null",
        tofile=f"b/{rel}" if repaired.is_file() else "/dev/null",
    ))
    # The two headers aren't edits. Lines beginning with literal ++ or -- still count.
    return (sum(line.startswith("+") for line in diff[2:]),
            sum(line.startswith("-") for line in diff[2:]), "".join(diff))


def compute_diff_stats(original_dir: Path, repaired_dir: Path) -> tuple[DiffStats, str]:
    original = {p.as_posix() for p in iter_repo_files(original_dir)}
    repaired = {p.as_posix() for p in iter_repo_files(repaired_dir)}
    stats = DiffStats(files_added=sorted(repaired - original), files_deleted=sorted(original - repaired))
    chunks = []
    for rel in sorted(original & repaired) + stats.files_added + stats.files_deleted:
        added, deleted, diff = _file_diff(original_dir / rel, repaired_dir / rel, rel)
        if not diff:
            continue
        chunks.append(diff)
        stats.lines_added += added
        stats.lines_deleted += deleted
        if rel in original and rel in repaired:
            stats.files_modified.append(rel)
    stats.total_changed_files = len(stats.files_added) + len(stats.files_deleted) + len(stats.files_modified)
    full_diff = "\n".join(chunks)
    stats.diff_preview = full_diff[:12000] + ("\n... [diff truncated in preview, see changes.diff] ..." if len(full_diff) > 12000 else "")
    return stats, full_diff


def reference_answer_info(problem: ProblemSpec) -> dict[str, Any]:
    """Count the official overlay against the baseline using the contestant's diff convention."""
    overlay = GOLDEN_PATCHES_DIR / problem.id
    if not overlay.is_dir():
        raise FileNotFoundError(problem.id)
    files = []
    for entry in iter_repo_files(overlay):
        rel = entry.as_posix()
        original = Path(problem.repo_dir) / entry
        added, deleted, _ = _file_diff(original, overlay / entry, rel)
        if original.is_file() and added == deleted == 0:
            continue
        files.append({"path": rel, "operation": "modified" if original.is_file() else "added",
                      "lines_added": added, "lines_deleted": deleted})
    added = sum(file["lines_added"] for file in files)
    deleted = sum(file["lines_deleted"] for file in files)
    return {"problem_id": problem.id, "code": problem.code, "forbidden_directory": f"golden_patches/{problem.id}/",
            "total_changed_files": len(files), "lines_added": added, "lines_deleted": deleted,
            "total_changed_lines": added + deleted, "files": files}


def copy_submission_workspace(source: Path, destination: Path, *, aliases: set[Path] | None = None) -> None:
    """Freeze the submitted files, omitting generated pytest aliases from the copy."""
    if aliases is None:
        aliases = check_workspace_tree(source)

    def ignore(directory: str, names: list[str]) -> set[str]:
        return _ignore_copy(directory, names) | {name for name in names if Path(directory) / name in aliases}

    shutil.copytree(source.resolve(), destination, symlinks=True, ignore=ignore)
    check_workspace_tree(destination, allow_pytest_aliases=False)


def archive_repaired_result(
    *,
    run_id: str,
    contestant_name: str,
    problem: ProblemSpec,
    attempt_number: int,
    sandbox_dir: Path,
    prompt_sha256: str,
    agent_summary: str,
    tool_trace: list[dict[str, Any]],
) -> tuple[Path, DiffStats]:
    """Automatically save contestant's repaired repo into temp_results/ (separate from original problems/)."""
    aliases = check_workspace_tree(sandbox_dir)
    contestant_slug = slugify(contestant_name)
    archive_dir = TEMP_RESULTS_DIR / run_id / contestant_slug / problem.id / f"attempt_{attempt_number}"
    if archive_dir.exists():
        shutil.rmtree(archive_dir, ignore_errors=True)
        if archive_dir.exists():
            # Fallback if Windows briefly holds a handle on previous attempt dir
            archive_dir = TEMP_RESULTS_DIR / run_id / contestant_slug / problem.id / f"attempt_{attempt_number}_{int(time.time())}"
    archive_dir.mkdir(parents=True, exist_ok=True)

    repaired_repo_dest = archive_dir / "repaired_repo"
    copy_submission_workspace(sandbox_dir, repaired_repo_dest, aliases=aliases)

    diff_stats, full_diff = compute_diff_stats(Path(problem.repo_dir), repaired_repo_dest)
    (archive_dir / "changes.diff").write_text(full_diff, encoding="utf-8")

    meta_payload = {
        "run_id": run_id,
        "contestant_name": contestant_name,
        "problem_id": problem.id,
        "problem_code": problem.code,
        "tier": problem.tier,
        "attempt_number": attempt_number,
        "prompt_sha256": prompt_sha256,
        "original_repo_path": problem.repo_dir,
        "repaired_repo_path": str(repaired_repo_dest),
        "diff_stats": diff_stats.model_dump(exclude={"diff_preview"}),
        "agent_summary": agent_summary,
        "tool_trace": tool_trace,
    }
    (archive_dir / "attempt_meta.json").write_text(
        json.dumps(meta_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return archive_dir, diff_stats


def write_judge_verdict_to_archive(archive_dir: Path, verdict_payload: dict[str, Any]) -> None:
    (archive_dir / "judge_verdict.json").write_text(
        json.dumps(verdict_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def cleanup_sandbox(sandbox_dir: Path) -> None:
    shutil.rmtree(sandbox_dir, ignore_errors=True)
    # Clean empty parent run dir in runtime_sandboxes
    parent = sandbox_dir.parent
    try:
        if parent.exists() and parent != SANDBOXES_DIR and not any(parent.iterdir()):
            parent.rmdir()
    except OSError:
        pass


def _archive_subdirs(directory: Path) -> list[Path]:
    try:
        with os.scandir(directory) as entries:
            paths = []
            for entry in entries:
                if not entry.is_dir(follow_symlinks=False):
                    continue
                info = entry.stat(follow_symlinks=False)
                if not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    paths.append(Path(entry.path))
            return paths
    except FileNotFoundError:
        return []


def _archive_run_dir(run_id: str) -> Path:
    root = TEMP_RESULTS_DIR.resolve()
    target = root / run_id
    if target.parent != root or target.name != run_id:
        raise ValueError("Invalid run_id path")
    return check_workspace_path(root, target)


def _attempt_archive_dirs(run_dir: Path, problem_id: str | None = None) -> list[Path]:
    return sorted(
        attempt
        for contestant in _archive_subdirs(run_dir)
        for problem in _archive_subdirs(contestant)
        if problem_id is None or problem.name == problem_id
        for attempt in _archive_subdirs(problem)
        if re.fullmatch(r"attempt_[0-9]+(?:_[0-9]+)?", attempt.name)
    )


def count_temp_result_runs() -> int:
    return len(_archive_subdirs(TEMP_RESULTS_DIR))


def list_temp_result_runs() -> list[dict[str, Any]]:
    """List archive entries from their known directory layout without scanning source copies."""
    root = TEMP_RESULTS_DIR.resolve()
    items = []
    for run_dir in _archive_subdirs(root):
        attempts = [p.relative_to(root).as_posix() for p in _attempt_archive_dirs(run_dir)]
        items.append({"run_id": run_dir.name, "path": str(run_dir),
                      "attempts_count": len(attempts), "attempts": attempts})
    return items


def temp_result_run_usage(run_id: str) -> dict[str, int | float]:
    run_dir = _archive_run_dir(run_id)
    if not run_dir.is_dir():
        raise FileNotFoundError(run_id)
    files = size_bytes = 0
    pending = [run_dir]
    while pending:
        directory = pending.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    info = entry.stat(follow_symlinks=False)
                    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        pending.append(Path(entry.path))
                    elif stat.S_ISREG(info.st_mode):
                        files += 1
                        size_bytes += info.st_size
        except FileNotFoundError:
            continue
    return {"file_count": files, "size_kb": round(size_bytes / 1024, 1)}


def _replace_archive_text(path: Path, text: str) -> None:
    pending = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        pending.write_text(text, encoding="utf-8")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def clear_problem_archive(run_id: str, problem_id: str) -> None:
    """Discard old repair details for one problem while keeping its verdict and score metadata."""
    run_dir = _archive_run_dir(run_id)
    for attempt_dir in _attempt_archive_dirs(run_dir, problem_id):
        if not remove_workspace_copy(attempt_dir / "repaired_repo", run_dir):
            raise OSError(f"无法清理旧代码副本 {attempt_dir}")
        (attempt_dir / "changes.diff").unlink(missing_ok=True)
        meta_path = check_workspace_path(run_dir, attempt_dir / "attempt_meta.json")
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            for key in ("repaired_repo_path", "agent_summary", "tool_trace"):
                meta.pop(key, None)
            for key in ("files_modified", "files_added", "files_deleted", "diff_preview"):
                meta.get("diff_stats", {}).pop(key, None)
            _replace_archive_text(meta_path, json.dumps(meta, indent=2, ensure_ascii=False))
        verdict_path = check_workspace_path(run_dir, attempt_dir / "judge_verdict.json")
        if verdict_path.is_file():
            verdict = json.loads(verdict_path.read_text(encoding="utf-8"))
            result = verdict.get("judge_result") or {}
            for key in ("stdout", "stderr"):
                result.pop(key, None)
            _replace_archive_text(verdict_path, json.dumps(verdict, indent=2, ensure_ascii=False))

    timeline = check_workspace_path(run_dir, "live_ops_timeline.jsonl")
    if timeline.is_file():
        lines = timeline.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [line for line in lines if not line.strip() or json.loads(line).get("problem_id") != problem_id]
        if len(kept) != len(lines):
            _replace_archive_text(timeline, "".join(kept))


def delete_temp_result_run(run_id: str) -> bool:
    target = _archive_run_dir(run_id)
    if not target.is_dir():
        return False
    if not remove_workspace_copy(target, TEMP_RESULTS_DIR.resolve()):
        raise OSError(f"无法删除场次归档 {target}")
    return True
