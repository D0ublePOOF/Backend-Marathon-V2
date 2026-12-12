"""Maintainer-only black-box qualification. All builds and submissions run in disposable copies."""
from __future__ import annotations

import argparse
import difflib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arena.catalog import compute_dir_sha256, iter_repo_files, load_all_problems
from arena.config import GOLDEN_PATCHES_DIR, JUDGE_SUITES_DIR, TIER_ORDER
from arena.judge import _resolve_command, build_runtime_env, evaluate_repaired_repo, run_public_smoke_tests
from arena.prompt_engine import CASEBOOKS
from arena.reference_answers import measure_reference, read_reference_manifest
from arena.sandbox import _ignore_copy, compute_diff_stats

SOURCE_FILE_BOUNDS = dict(
    bronze=(35, 55),
    silver=(55, 90),
    gold=(90, 150),
    diamond=(150, 240),
    king=(240, None),
)
PATCH_FILE_BOUNDS = dict(bronze=(4, 7), silver=(6, 10), gold=(10, 16), diamond=(15, 25), king=(22, None))
PATCH_LINE_BOUNDS = dict(bronze=(60, 150), silver=(140, 280), gold=(260, 480), diamond=(420, 800), king=(650, None))
PATCHED_RUNTIME_CAP_MS = dict(bronze=12_000, silver=12_000, gold=20_000, diamond=28_000, king=40_000)
# These public behaviors already work when exercised from valid historical state.
# Pin their identities so a lost regression and a new accidental pass cannot cancel each other out.
ORIGINAL_PASSING_CHECKS = {
    "D2": {"test_editorial_rank_respects_stemming_and_query_limits",
           "test_proof_modes_reconstruct_both_historical_texts",
           "test_missing_batch_row_can_be_filed_under_the_same_ticket_after_import"},
    "K2": {"package_strict_atomic", "sample_view_cutoff_equality", "sample_report_matches_history"},
    "K3": {"test_invoice_uses_terms_after_repair", "test_night_blocked_is_terminal",
           "test_manifest_cross_format_replay", "test_manifest_export_formats", "test_night_active_owner_exclusive"},
}

# Passing sets describe one exact starting repository and judge.
BASELINE_EDITIONS = {
    'D2': ('5528793d30d0f2e05b98e7d5377f99a98574a5430c4434dd3e14f38faa477478',
           'd90d09fc0ac9eca1b98e3b7eb4fcb3a82f1702417bb39a93d303e40fe351a594'),
    'K2': ('7dc6ba99600c78eafe8a24e44af4188ede4a499efc87e6b28594a501cba12c78',
           '0fc2b1fd98b616076d67ae10ede333c2eed415bb9270c4756e5c159c747551a6'),
    'K3': ('95542121c3c6d0de27f3a170a7aadae813f226254207f7caad19a5617cc3cf0b',
           '520db7fa67f604f2fb2751b35606128bdc8930c89aed161610a4bf58b4ea4c47'),
}
TIMEOUT_FLOORS = dict(bronze=60, silver=75, gold=100, diamond=120, king=150)
MARKER = re.compile(
    r"(?:#|//)\s*(?:bug(?:\s*\d*)?|fix\b|todo\s*:\s*fix\b)|\b(?:buggy|broken)\b",
    re.I,
)
INFRASTRUCTURE_FAILURE = re.compile(
    r"^ERROR |errors? during collection|^Traceback \(most recent call last\):|"
    r"^E\s+(?:(?:\w+\.)*(?:CalledProcessError|ChildProcessError|FileNotFoundError|ImportError|"
    r"ModuleNotFoundError|SyntaxError|TimeoutExpired|TimeoutError|ConnectionRefusedError|ConnectionResetError)|"
    r"RuntimeError: startup failed)\b|(?:code: )?['\"]MODULE_NOT_FOUND['\"]|"
    r"^E\s+AssertionError: parallel requests exceeded their deadline",
    re.M,
)
# Multiple K1 service desks can log the same rejected foreign key concurrently.
# Windows can interleave their tracebacks line by line on inherited stderr.
K1_SERVICE_FRAME = re.compile(
    r'^  File "[^"]+[\\/]shishan_judge_K1_[^"\\/]+[\\/]repo[\\/]core[\\/]([^"]+)", line \d+, in (\w+)$'
)
# An optional readline hook imported by pytest can write this exact destructor
# diagnostic to stderr after its verdict on Windows hosts without a console.
READLINE_SHUTDOWN = re.compile(
    r"^Exception ignored in: <function Console\.__del__ at 0x[0-9A-Fa-f]+>\r?\n"
    r"Traceback \(most recent call last\):\r?\n"
    r'  File "[^"\r\n]*[/\\]pyreadline3[/\\]console[/\\]console\.py", line (?:254|255), in __del__\r?\n'
    r"(?:[ \t]+[^\r\n]*\r?\n)*"
    r"OSError: \[WinError -1073741816\] Windows Error 0xc0000008[ \t]*\r?$",
    re.M,
)
PRIVATE = {"__hidden_judge__", "judge_suites", "golden_patches"}
PATCH_EXCLUDE = PRIVATE | {"tests"}
LANGUAGES = {
    ".js": "node", ".cjs": "node", ".mjs": "node", ".ts": "node", ".py": "python",
    ".java": "java", ".rs": "rust", ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp",
    ".c": "cpp", ".h": "cpp", ".hpp": "cpp", ".cs": "dotnet",
}
RUNTIME_DATA = {".sql", ".json", ".yaml", ".yml", ".toml", ".ini", ".properties"}
ABLATION_TIERS = {"gold", "diamond", "king"}
# Each tuple names the normal entry files and the independently reversible
# compatibility or maintenance changes. Keep mixed-version schemas readable.
ABLATION_PATHS = {
    "G1": (("gateway/compat/casePick.js", "gateway/stockView.js"), ("app/services/sweeper.py",)),
    "G2": (("app/compat/desktop.py",), ("app/archive/dispatch_report.py",)),
    "G3": (("src/app.js",), ("src/compat/client.js",)),
    "D1": (("gateway/customerView.js",), ("journal/closing_service.py",)),
    "D2": (("gateway/recovery_packet.js",), ("gateway/recovery_finish.js",)),
    "D3": (("gateway/partners/shiftSheet.js", "gateway/payload.js"), ("relay/sweeper.py",)),
    "K1": (("core/pool_quote.py", "core/pool_archive.py"), ("core/fund_book.py", "gateway/translate.js")),
    "K2": (("gateway/translate.js", "gateway/projection.js"), ("core/restore.py", "core/checkpoints.py")),
    "K3": (("gateway/maintenance_entry.js", "gateway/maintenance_packet.js"), ("hub/maintenance.py",)),
}
PATROL_PATCH = {
    Path("ops/patrol.py"), Path("core/deferred/patrol.py"),
    Path("sql/deferred/patrol_claim.sql"), Path("sql/deferred/patrol_receipt_write.sql"),
}


def within(value, bounds):
    low, high = bounds
    return low <= value and (high is None or value <= high)


def runtime_source(rel):
    non_runtime = {"test", "tests", "samples", "fixtures", "docs", "examples", "legacy_upstream"}
    if non_runtime.intersection(rel.parts) or rel.parts[:2] == ("ops", "archive") or rel.parts[0] == "tapes":
        return False
    return rel.name != "package.json" and rel.suffix.lower() in LANGUAGES.keys() | RUNTIME_DATA


def logical_lines(path):
    if not path.is_file():
        return []
    text = path.read_text("utf-8-sig", errors="strict")
    if path.suffix == ".py":
        tokens = tokenize.generate_tokens(io.StringIO(text).readline)
        excluded = {tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT, tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER}
        lines = {}
        for token in tokens:
            if token.type not in excluded:
                lines.setdefault(token.start[0], []).append(token.string)
        return [tuple(parts) for parts in lines.values()]
    # Formatting-only changes and standalone comments are outside the patch
    # budget. Preserve whitespace inside strings and the order of operations.
    return [line.strip() for line in text.splitlines() if line.strip()
            and not line.lstrip().startswith(("//", "# ", "/*", "* ", "*/", "--"))]


def effective_diff(original, patch, files):
    return sum((i2 - i1) + (j2 - j1)
               for rel in files if runtime_source(rel)
               for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
                   a=logical_lines(original / rel), b=logical_lines(patch / rel), autojunk=False,
               ).get_opcodes() if tag != "equal")


def collect_checks(problem, workspace):
    suite = workspace / "__hidden_judge__"
    shutil.copytree(JUDGE_SUITES_DIR / problem.id, suite, ignore=_ignore_copy)
    cmd = _resolve_command(problem.hidden_test_cmd, problem.runtime)
    pytest_runner = problem.hidden_test_cmd[0] == "pytest"
    cmd += ["--collect-only", "-q", "-o", "addopts=", "-o", "console_output_style=classic"] if pytest_runner else ["--list-checks"]
    # pytest -qq suppresses individual node IDs. Keep one quiet flag for collection.
    if pytest_runner:
        cmd = [arg for arg in cmd if arg != "-q"] + ["-q"]
    result = subprocess.run(cmd, cwd=workspace, env=build_runtime_env(workspace, problem.runtime),
                            capture_output=True, text=True, encoding="utf8", errors="replace", timeout=60)
    if result.returncode:
        raise RuntimeError(f"Could not enumerate {problem.code} checks: {result.stdout[-2000:]} {result.stderr[-2000:]}")
    if pytest_runner:
        return [line.split("::", 1)[1].strip() for line in result.stdout.splitlines()
                if line.startswith("__hidden_judge__") and "::" in line]
    return json.loads(result.stdout.strip())


def application_stderr(stderr):
    header = "Traceback (most recent call last):"
    start = stderr.find(header)
    if start < 0:
        return stderr
    handled = rejected = False
    for line in stderr[start:].splitlines():
        if line == header or not line.strip() or line.startswith("    "):
            continue
        if line == "sqlite3.IntegrityError: FOREIGN KEY constraint failed":
            rejected = True
            continue
        frame = K1_SERVICE_FRAME.fullmatch(line)
        if not frame or (frame[1] == "worker.py" and frame[2] != "serve"):
            return stderr
        handled |= frame[1] == "worker.py" and frame[2] == "serve"
    return stderr[:start] if handled and rejected else stderr


def measure(result, state, expected="pass", *, expected_total=None, strict=True):
    total, yes, no = result.tests_total, result.tests_passed, result.tests_failed
    summary = (result.stdout or "") + "\n" + (result.stderr or "")
    print(f"  {state:<22} {yes}/{total}, exit={result.exit_code}, {result.duration_ms} ms", flush=True)
    passed = result.passed and result.exit_code == 0 and yes == total and no == 0
    report = result.feedback
    stderr = READLINE_SHUTDOWN.sub("", result.stderr or "")
    if report and report.total == total and report.failed and not (report.not_run or report.unconfirmed):
        stderr = application_stderr(stderr)
    diagnostics = (result.stdout or "") + "\n" + stderr
    infrastructure_failure = INFRASTRUCTURE_FAILURE.search(diagnostics) if expected in {"fail", "partial"} else None
    if expected == "fail":
        passed = (not result.passed and result.exit_code == 1 and no == total and yes == 0
                  and not infrastructure_failure)
    if expected == "partial":
        passed = not result.passed and result.exit_code == 1 and no > 0 and not infrastructure_failure
    incomplete = report is not None and (report.total != total or report.passed != yes or report.failed != no
                                         or report.not_run or report.unconfirmed)
    invalid = total <= 0 or total != yes + no or not passed or incomplete
    invalid_count = expected_total is not None and total != expected_total
    counts = {"passed": yes, "failed": no, "total": total, "exit": result.exit_code, "ms": result.duration_ms}
    if invalid or invalid_count:
        reason = result.summary
        if incomplete:
            reason = f"incomplete case evidence ({report.passed} passed, {report.failed} failed, " \
                     f"{report.not_run} not run, {report.unconfirmed} unconfirmed): {reason}"
        if invalid_count:
            reason = f"expected {expected_total} declared checks, got {total}: {reason}"
        if infrastructure_failure:
            reason = f"infrastructure failure ({infrastructure_failure.group().strip()}): {reason}"
        if strict:
            raise RuntimeError(f"{state}: {reason}\n{summary}")
        counts["diagnostic"] = reason
        if infrastructure_failure or result.exit_code != 1 or yes == 0:
            counts["output_tail"] = summary[-2000:].strip()
    return counts


def qualify(problem, ablation_only, audit=False, *, reference=None, legacy_budget=False, all_red=False, golden_only=False):
    original = Path(problem.repo_dir)
    patch = GOLDEN_PATCHES_DIR / problem.id
    paths = iter_repo_files(original)
    source_files = [rel for rel in paths if runtime_source(rel)]
    violations = []
    book = CASEBOOKS.get(problem.code)
    if not book or not book.get("incidents") or not book.get("rules"):
        violations.append("the published problem needs an incident report and business acceptance rules")
    declared = [point.check for point in problem.assessment_points]
    descriptions = [point.criterion.strip() for point in problem.assessment_points]
    if not declared:
        violations.append("the problem needs at least one published behavioral check")
    if len(set(declared)) != len(declared) or len(set(descriptions)) != len(declared) or not all(descriptions):
        violations.append("each judge check must have a unique ID and a distinct behavioral criterion")
    challenges = [point for point in problem.assessment_points if point.challenge]
    mechanisms = {point.mechanism.strip() for point in challenges}
    if "" in mechanisms or len(mechanisms) < min(3, len(challenges)):
        violations.append("describe the distinct business mechanisms exercised by the challenge checks")
    hints = [hint.strip() for group in problem.retry_focus for hint in group]
    if (len(problem.retry_focus) != problem.max_attempts - 1 or not all(problem.retry_focus)
            or not all(hints) or len(set(hints)) != len(hints)):
        violations.append("each retry round needs its own focus")
    if not within(len(source_files), SOURCE_FILE_BOUNDS[problem.tier]):
        violations.append(f"runtime source files {len(source_files)} outside {SOURCE_FILE_BOUNDS[problem.tier]}")
    if (problem.timeout_seconds or 0) < TIMEOUT_FLOORS[problem.tier]:
        violations.append(f"timeout_seconds below {TIMEOUT_FLOORS[problem.tier]}")
    for rel in paths:
        if (PRIVATE.intersection(rel.parts) or MARKER.search(rel.as_posix())
                or MARKER.search((original / rel).read_text("utf-8-sig", errors="replace"))):
            violations.append(f"source marker or misplaced file: {rel}")
    if any(not (original / hint).is_dir() or problem.tier != "bronze" for hint in problem.entry_files_hint):
        violations.append("entry hint is too precise")
    patch_files = iter_repo_files(patch)
    low, high = PATCH_FILE_BOUNDS[problem.tier]
    # A published edition pins the exact repair, including every path and line count.
    # The former uniform upper budgets remain available for comparisons with that edition.
    if len(patch_files) < low or (legacy_budget and not within(len(patch_files), (low, high))):
        violations.append(f"patch file count {len(patch_files)} violates the selected budget")
    measured = measure_reference(problem)
    if reference is not None and measured != reference:
        violations.append("published reference differs from the current repository, suite, prompt or repair")
    if not patch_files or any(PATCH_EXCLUDE.intersection(rel.parts) or (original.joinpath(rel).is_file()
            and original.joinpath(rel).read_bytes() == patch.joinpath(rel).read_bytes()) for rel in patch_files):
        violations.append("redundant or misplaced patch")
    changed_lines = effective_diff(original, patch, patch_files)
    if changed_lines < PATCH_LINE_BOUNDS[problem.tier][0] or (legacy_budget and not within(changed_lines, PATCH_LINE_BOUNDS[problem.tier])):
        violations.append(f"effective patch lines {changed_lines} outside {PATCH_LINE_BOUNDS[problem.tier]}")
    print(f"{problem.code}: {len(source_files)} runtime source / {len(paths)} total files, "
          f"{len(patch_files)} patch files, {changed_lines} effective lines", flush=True)
    record = {
        "id": problem.id,
        "sha256": compute_dir_sha256(original)[0],
        "patch_sha256": compute_dir_sha256(patch)[0],
        "judge_sha256": compute_dir_sha256(ROOT / "judge_suites" / problem.id)[0],
        "files": len(paths),
        "assessment_points": len(declared),
        "challenge_points": len(challenges),
        "source_files": len(source_files),
        "patch_files": len(patch_files),
        "changed_lines": changed_lines,
        "violations": violations,
    }
    if violations and not audit:
        raise ValueError(f"{problem.code}: {', '.join(violations)}")
    with tempfile.TemporaryDirectory(prefix=f"qualify_{problem.code}_") as tmp:
        def copy(name, selected=()):
            dest = Path(tmp) / name
            shutil.copytree(original, dest, ignore=_ignore_copy)
            for rel in selected:
                target = dest / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(patch / rel, target)
            return dest

        collection = collect_checks(problem, copy("collection"))
        if sorted(collection) != sorted(declared):
            raise ValueError(f"{problem.code} published checks differ from the runner: "
                             f"missing={set(declared) - set(collection)}, undeclared={set(collection) - set(declared)}")

        if ablation_only:
            entry, recovery = (set(map(Path, group)) for group in ABLATION_PATHS[problem.code])
            full = set(patch_files)
            restore_groups = {"without_recovery": recovery}
            if problem.code == "K2":
                restore_groups["without_patrol"] = PATROL_PATCH
            missing = (entry | set().union(*restore_groups.values())) - full
            if missing:
                violations.append(f"ablation control missing from patch: {sorted(map(str, missing))}")
            language_files = {}
            for rel in patch_files:
                language = LANGUAGES.get(rel.suffix.lower())
                if language:
                    language_files.setdefault(language, set()).add(rel)
            minimum = 3 if problem.tier == "king" else 2
            if len(language_files) < minimum:
                violations.append(f"expected at least {minimum} patched languages")
            controls = {f"without_{lang}": full - group for lang, group in sorted(language_files.items())}
            controls["entry_only"] = full & entry
            controls.update({label: full - group for label, group in restore_groups.items()})
            record["ablations"] = {}
            for label, files in controls.items():
                dest = copy(label, files)
                result = evaluate_repaired_repo(dest, problem)
                counts = measure(result, "hidden " + label, "fail" if all_red else "partial",
                                 expected_total=len(declared), strict=not audit)
                counts["reverted_paths"] = sorted(rel.as_posix() for rel in full - files)
                record["ablations"][label] = counts
                if "diagnostic" in counts:
                    violations.append(f"{label}: partial repair did not produce the required business failure, got {counts['diagnostic']}")
            if len({case["total"] for case in record["ablations"].values()}) != 1:
                violations.append("Scenario count changed across ablation controls")
        else:
            fixed = copy("fixed", patch_files)
            actual, _ = compute_diff_stats(original, fixed)
            published = measured["answer"]
            if (actual.total_changed_files, actual.lines_added, actual.lines_deleted) != (
                published["total_changed_files"], published["lines_added"], published["lines_deleted"]
            ):
                raise ValueError("reference answer statistics disagree with the judged repair")
            runs = [
                ("fixed_smoke", "patched smoke", run_public_smoke_tests, fixed, "pass"),
                ("fixed_hidden", "patched hidden", evaluate_repaired_repo, fixed, "pass"),
            ]
            if not golden_only:
                raw = copy("original")
                pinned = ORIGINAL_PASSING_CHECKS.get(problem.code)
                identity = (measured["repo_sha256"], measured["judge_sha256"])
                baseline = pinned if BASELINE_EDITIONS.get(problem.code) == identity else None
                runs[:0] = [
                    ("raw_smoke", "original smoke", run_public_smoke_tests, raw, "pass"),
                    ("raw_hidden", "original hidden", evaluate_repaired_repo, raw, "partial"),
                ]
            for key, state, execute, path, expected in runs:
                if key == "raw_hidden":
                    observed = set()
                    result = execute(path, problem, passed_checks=observed)
                    record["original_passing_checks"] = sorted(observed)
                    if result.tests_passed != len(observed) or (baseline is not None and observed != baseline):
                        reason = f"original pass set mismatch: expected {baseline}, observed {sorted(observed)}, reported {result.tests_passed}"
                        violations.append(reason)
                        if not audit:
                            raise ValueError(f"{problem.code}: {reason}")
                else:
                    result = execute(path, problem)
                counts = measure(result, state, expected, expected_total=len(declared) if "hidden" in state else None,
                                 strict=not audit)
                record[key] = counts
                if "diagnostic" in counts:
                    violations.append(f"{state}: {counts['diagnostic']}")
            timeout_seconds = problem.timeout_seconds or 45
            runtime_cap_ms = min(PATCHED_RUNTIME_CAP_MS[problem.tier], int(timeout_seconds * 1000 / 3.5))
            if record["fixed_hidden"]["ms"] > runtime_cap_ms:
                violations.append(f"patched hidden {record['fixed_hidden']['ms']} ms exceeds {runtime_cap_ms} ms")
                if not audit:
                    raise RuntimeError(f"{problem.code}: {violations[-1]}")
            if not golden_only and record["raw_hidden"]["total"] != record["fixed_hidden"]["total"]:
                violations.append("Scenario count changed across submissions")
    if violations and not audit:
        raise ValueError(f"{problem.code}: {', '.join(violations)}")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection", nargs="*", help="Tier names or problem codes")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--ablate", action="store_true", help="Run partial patches for gold, diamond and king")
    modes.add_argument("--golden-only", action="store_true", help="Check release inputs and run only the official repair through the public and formal judges")
    parser.add_argument("--all-red", action="store_true", help="For ablations, also require every independent check to fail")
    parser.add_argument("--candidate", action="store_true", help="Qualify an unpublished revision before freezing it")
    parser.add_argument("--legacy-budget", action="store_true", help="Also check the earlier edition's patch file and effective line ceilings")
    parser.add_argument("--audit", action="store_true", help="Record unmet gates and continue safe checks")
    parser.add_argument("--json", type=Path, help="Write counts and durations to this file")
    args = parser.parse_args()
    bank = load_all_problems()
    if len(bank) != 15 or len({p.category for p in bank}) != 15:
        raise ValueError("Expected 15 distinct problems and business categories")
    selected = [p for p in bank if (not args.selection or p.tier in args.selection or p.code in args.selection)
                and (not args.ablate or p.tier in ABLATION_TIERS)]
    if any(sum(p.tier == tier for p in bank) != 3 for tier in TIER_ORDER):
        raise ValueError("Expected three problems in every tier")
    for previous, current in zip(selected, selected[1:]):
        if current.file_count <= previous.file_count:
            raise ValueError(f"{current.code} must have more files than {previous.code}")
    if not selected:
        parser.error("no matching problems")
    published = {} if args.candidate else read_reference_manifest()
    records = [qualify(p, args.ablate, args.audit, reference=None if args.candidate else published[p.id],
                       legacy_budget=args.legacy_budget, all_red=args.all_red, golden_only=args.golden_only) for p in selected]
    for before, after in zip(records, records[1:]):
        if after["source_files"] <= before["source_files"]:
            after["violations"].append(f"runtime source count must exceed {before['id']}")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for record in records:
        for violation in record["violations"]:
            print(f"{record['id']}: {violation}", file=sys.stderr)
    return int(any(record["violations"] for record in records))


if __name__ == "__main__":
    raise SystemExit(main())
