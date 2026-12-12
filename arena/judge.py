"""Hidden test suite judge executor for Python and Node.js backend challenges."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from arena.access_guard import check_workspace_tree
from arena.config import DEFAULT_JUDGE_TIMEOUT_SECONDS, JUDGE_SUITES_DIR, SHARED_NODE_MODULES
from arena.judge_assertions import instrument_suite
from arena.judge_feedback import build_feedback
from arena.models import JudgeResult, ProblemSpec
from arena.sandbox import _ignore_copy


def _parse_pytest_counts(output: str) -> tuple[int, int, int]:
    passed = 0
    failed = 0
    m_pass = re.search(r"(\d+)\s+passed", output)
    m_fail = re.search(r"(\d+)\s+failed", output)
    m_err = re.search(r"(\d+)\s+error", output)
    if m_pass:
        passed = int(m_pass.group(1))
    if m_fail:
        failed += int(m_fail.group(1))
    if m_err:
        failed += int(m_err.group(1))
    return passed + failed, passed, failed


def _parse_node_test_counts(output: str) -> tuple[int, int, int]:
    m_total = re.search(r"(?:#|ℹ|i)\s*tests\s+(\d+)", output)
    m_pass = re.search(r"(?:#|ℹ|i)\s*pass\s+(\d+)", output)
    m_fail = re.search(r"(?:#|ℹ|i)\s*fail\s+(\d+)", output)
    total = int(m_total.group(1)) if m_total else 0
    passed = int(m_pass.group(1)) if m_pass else 0
    failed = int(m_fail.group(1)) if m_fail else 0
    if total == 0 and (passed or failed):
        total = passed + failed
    return total, passed, failed


def _parse_generic_counts(output: str) -> tuple[int, int, int]:
    # Universal marker for Java/Rust/C++/polyglot custom runners
    m_uni = re.search(r"SHISHAN_TEST_RESULT:\s*passed=(\d+)\s+failed=(\d+)\s+total=(\d+)", output)
    if m_uni:
        p, f, t = int(m_uni.group(1)), int(m_uni.group(2)), int(m_uni.group(3))
        return t, p, f
    # Cargo test: test result: ok. 5 passed; 0 failed;
    m_rust = re.search(r"test result:.*?(\d+)\s+passed;\s*(\d+)\s+failed", output)
    if m_rust:
        p, f = int(m_rust.group(1)), int(m_rust.group(2))
        return p + f, p, f
    # Try pytest, then node --test
    t, p, f = _parse_pytest_counts(output)
    if t > 0:
        return t, p, f
    return _parse_node_test_counts(output)


def build_runtime_env(eval_dir: Path, runtime: str) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["SHISHAN_EVAL_DIR"] = str(eval_dir)
    # Always expose BOTH PYTHONPATH and NODE_PATH so polyglot cross-language stacks work seamlessly!
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(eval_dir) + (os.pathsep + existing if existing else "")
    existing_node = env.get("NODE_PATH", "")
    shared = str(SHARED_NODE_MODULES)
    env["NODE_PATH"] = shared + (os.pathsep + existing_node if existing_node else "")
    return env


def run_public_smoke_tests(sandbox_dir: Path, problem: ProblemSpec, timeout: int = 25) -> JudgeResult:
    """Run ONLY the problem's public smoke test suite inside the contestant's sandbox."""
    if not problem.public_test_cmd:
        return JudgeResult(passed=True, exit_code=0, summary="No public smoke test configured.")
    check_workspace_tree(sandbox_dir)
    cmd = _resolve_command(problem.public_test_cmd, problem.runtime)
    env = build_runtime_env(sandbox_dir, problem.runtime)
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(sandbox_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        dur = int((time.perf_counter() - t0) * 1000)
        check_workspace_tree(sandbox_dir)
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        total, passed, failed = _parse_generic_counts(combined)
        ok = proc.returncode == 0
        return JudgeResult(
            passed=ok,
            exit_code=proc.returncode,
            tests_total=total,
            tests_passed=passed,
            tests_failed=failed,
            duration_ms=dur,
            stdout=(proc.stdout or "")[-8000:],
            stderr=(proc.stderr or "")[-4000:],
            summary=f"Public tests: {'PASS' if ok else 'FAIL'} ({passed}/{total} passed)",
        )
    except subprocess.TimeoutExpired as exc:
        dur = int((time.perf_counter() - t0) * 1000)
        return JudgeResult(
            passed=False,
            exit_code=-1,
            duration_ms=dur,
            stderr=f"Public test execution timed out after {timeout}s: {exc}",
            summary=f"Public tests TIMEOUT ({timeout}s)",
        )


def _resolve_command(cmd: list[str], runtime: str) -> list[str]:
    resolved = list(cmd)
    if resolved and resolved[0] in ("python", "python3"):
        resolved[0] = sys.executable
    elif resolved and resolved[0] == "pytest":
        resolved = [sys.executable, "-m", "pytest"] + resolved[1:]
    return resolved


def _kill_process_tree(proc: subprocess.Popen) -> None:
    """Terminate a process and all its child processes cleanly on Windows/POSIX."""
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=8,
            )
        except Exception:
            pass
    else:
        try:
            os.killpg(proc.pid, 9)
        except Exception:
            pass
    if proc.poll() is None:
        # Some restricted Windows hosts reject taskkill while our original
        # process handle still has permission to terminate the child.
        try:
            proc.kill()
        except ProcessLookupError:
            pass


def evaluate_repaired_repo(
    repaired_repo_dir: Path,
    problem: ProblemSpec,
    timeout: int = DEFAULT_JUDGE_TIMEOUT_SECONDS,
    *, passed_checks: set[str] | None = None,
) -> JudgeResult:
    """Evaluate repaired repo against HIDDEN judge test suite in a disposable evaluation copy."""
    raw_timeout = int(problem.timeout_seconds or timeout)
    # Enforce safe minimum timeout floor so compiled/polyglot stacks never false-timeout valid fixes
    if problem.runtime in ("java", "rust", "cpp", "dotnet", "polyglot"):
        effective_timeout = max(raw_timeout, 90)
    else:
        effective_timeout = max(raw_timeout, 45)
    hidden_suite_dir = JUDGE_SUITES_DIR / problem.id
    if not hidden_suite_dir.exists():
        return JudgeResult(
            passed=False,
            exit_code=-2,
            stderr=f"Hidden judge suite missing at {hidden_suite_dir}",
            summary="Judge suite missing",
            feedback=build_feedback(problem, "", (0, 0, 0), unavailable=True),
        )

    with tempfile.TemporaryDirectory(prefix=f"shishan_judge_{problem.code}_") as tmp:
        check_workspace_tree(repaired_repo_dir)
        eval_dir = Path(tmp) / "repo"
        shutil.copytree(repaired_repo_dir, eval_dir, ignore=_ignore_copy)

        # Inject hidden tests into isolated __hidden_judge__ folder inside eval_dir
        hidden_dest = eval_dir / "__hidden_judge__"
        shutil.copytree(hidden_suite_dir, hidden_dest, ignore=_ignore_copy)

        cmd = _resolve_command(problem.hidden_test_cmd, problem.runtime)
        env = build_runtime_env(eval_dir, problem.runtime)
        env["PYTHONUNBUFFERED"] = "1"
        events_path = None
        observer = Path(tmp) / "observer"
        observer.mkdir()
        shutil.copyfile(Path(__file__).with_name("judge_observation.py"), observer / "judge_observation.py")
        env["PYTHONPATH"] = str(observer) + os.pathsep + env["PYTHONPATH"]
        instrument_suite(hidden_dest)
        if cmd[1:3] == ["-m", "pytest"]:
            shutil.copyfile(Path(__file__).with_name("pytest_case_reporter.py"), observer / "pytest_case_reporter.py")
            events_path = observer / "events.jsonl"
            env["SHISHAN_JUDGE_EVENTS"] = str(events_path)
            env.pop("PYTEST_ADDOPTS", None)
            cmd += ["-p", "pytest_case_reporter", "--maxfail=0", "--continue-on-collection-errors", "-o", "addopts="]
        t0 = time.perf_counter()
        try:
            proc = subprocess.Popen(
                cmd, cwd=str(eval_dir), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace", start_new_session=os.name != "nt",
            )
        except OSError:
            return JudgeResult(passed=False, exit_code=-2, summary="判题进程未能启动",
                               feedback=build_feedback(problem, "", (0, 0, 0), unavailable=True))
        try:
            out, err = proc.communicate(timeout=effective_timeout)
            check_workspace_tree(eval_dir)
            dur = int((time.perf_counter() - t0) * 1000)
            combined = (out or "") + "\n" + (err or "")
            total, passed, failed = _parse_generic_counts(combined)
            feedback = build_feedback(problem, combined, (total, passed, failed), events_path=events_path,
                                      unavailable=events_path is not None and proc.returncode in (4, 5),
                                      passed_checks=passed_checks)
            expected = problem.assessment_point_count
            ok = proc.returncode == 0 and total > 0 and passed == total and failed == 0
            if feedback.failed or feedback.not_run or feedback.unconfirmed:
                ok = False
            if expected and total != expected:
                ok = False
                summary = f"评测项数量不符：题面 {expected} 项，实际执行 {total} 项"
            else:
                summary = f"{'PASS' if ok else 'FAIL'} ({passed}/{total} hidden tests passed, {dur}ms)"
            return JudgeResult(
                passed=ok,
                exit_code=proc.returncode,
                tests_total=total,
                tests_passed=passed,
                tests_failed=failed,
                duration_ms=dur,
                stdout=(out or "")[-12000:],
                stderr=(err or "")[-6000:],
                summary=summary,
                feedback=feedback,
            )
        except subprocess.TimeoutExpired as timeout_error:
            _kill_process_tree(proc)
            try:
                out, err = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired as late:
                out = late.output or timeout_error.output or ""
                err = late.stderr or timeout_error.stderr or ""
            out = out.decode("utf-8", errors="replace") if isinstance(out, bytes) else out
            err = err.decode("utf-8", errors="replace") if isinstance(err, bytes) else err
            dur = int((time.perf_counter() - t0) * 1000)
            combined = (out or "") + "\n" + (err or "")
            feedback = build_feedback(problem, combined, _parse_generic_counts(combined), events_path=events_path,
                                      timed_out=True)
            return JudgeResult(
                passed=False,
                exit_code=-1,
                tests_total=feedback.total,
                tests_passed=feedback.passed,
                tests_failed=feedback.failed,
                duration_ms=dur,
                stdout=(out or "")[-8000:],
                stderr=(
                    f"Hidden judge suite timed out after {effective_timeout}s "
                    f"(possible deadlock, infinite loop, or server boot hang).\n{(err or '')[-4000:]}"
                ),
                summary=f"TIMEOUT after {effective_timeout}s",
                feedback=feedback,
            )
