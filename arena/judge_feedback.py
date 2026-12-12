"""Turn complete runner evidence into a public, per-submission diagnostic."""

from __future__ import annotations

import ast
import json
import re
from collections import Counter
from pathlib import Path

from arena.judge_observation import comparison_event, difference
from arena.models import FeedbackGroup, JudgeFeedback, JudgeResult, ProblemSpec
from arena.prompt_engine import public_feedback_contract


def _public_word(value, public):
    if not isinstance(value, str) or not re.fullmatch(r"[\w-]{1,48}", value) or value.startswith("test_"):
        return None
    if value.isascii() and not re.search(r"(?<![a-zA-Z0-9_])" + re.escape(value) + r"(?![a-zA-Z0-9_])", public):
        return None
    return value if value in public else None


_MONEY_FIELDS = {"low", "high", "gross", "covered", "net", "delta", "balance", "amount", "face",
                 "available", "expired", "spent", "returned", "uncovered", "issued"}


def _display(value, public, field=None):
    if not isinstance(value, dict):
        return None
    kind = value.get("kind")
    if kind == "literal" and (value.get("value") is None or type(value["value"]) is bool):
        return json.dumps(value.get("value"))
    if kind == "number" and re.fullmatch(r"-?\d{1,36}(?:\.\d{1,36})?(?:[eE][+-]?\d{1,3})?", str(value.get("value", ""))):
        return str(value["value"])
    if kind == "rational" and re.fullmatch(r"-?\d{1,39}(?:/[1-9]\d{0,38})?", str(value.get("value", ""))):
        return str(value["value"])
    if kind == "text":
        text = value.get("value")
        if isinstance(text, str) and re.fullmatch(r"-?\d{1,20}(?:\.\d{1,9})?", text):
            return "文本 " + text
        if field in _MONEY_FIELDS and isinstance(text, str) and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,35})", text):
            return "文本 " + text
        return _public_word(text, public)
    if kind in ("sequence", "mapping") and type(value.get("size")) is int and value["size"] >= 0:
        return f"{value['size']} 个" + ("字段" if kind == "mapping" else "元素")
    return None


def _cause(error):
    if not isinstance(error, str):
        return ""
    if error in {"TimeoutError", "TimeoutExpired", "Empty"}:
        return "等待服务或并发操作完成时超时"
    if error in {"ConnectionError", "ConnectionRefusedError", "URLError", "BrokenPipeError", "RemoteDisconnected"}:
        return "与服务的连接未能完成"
    if error in {"CalledProcessError", "FileNotFoundError", "ModuleNotFoundError", "ImportError", "PermissionError"}:
        return "依赖、文件或子进程未能正常启动或完成"
    if error in {"ValueError", "TypeError", "JSONDecodeError", "UnicodeDecodeError"}:
        return "返回值的类型、格式或编码无法按约定处理"
    if error == "IndexError":
        return "返回的序列中没有所需位置"
    if error == "KeyError":
        return "返回的数据缺少所需字段"
    return ""


def _symptom(event, public):
    if comparisons := event.get("comparisons"):
        symptoms = []
        for item in comparisons:
            symptom, expected, actual = _symptom(item, public)
            if expected is not None:
                symptom += f"，期望 {expected}"
            if actual is not None:
                symptom += f"，实测 {actual}"
            symptoms.append(symptom)
        return "。".join(dict.fromkeys(symptoms)), None, None
    obs = event.get("observation") if isinstance(event.get("observation"), dict) else {}
    side = event.get("expected_side")
    field = _public_word(obs.get("field") or event.get("field"), public)
    raw_operation = event.get("operation")
    operation = _public_word(raw_operation, public)
    if not operation and isinstance(raw_operation, str) and re.fullmatch(r"/[A-Za-z0-9_/-]{1,100}", raw_operation):
        operation = raw_operation if raw_operation in public else None
    path = obs.get("path")
    path = path if isinstance(path, (list, tuple)) else ()
    http = obs.get("http_response") is True
    body_path = path[1:] if http and path and path[0] == 1 else path
    names = []
    for key in body_path[:8]:
        if type(key) is int and 0 <= key < 10000:
            names.append(f"[{key}]")
        elif http and key == "error":
            names.append(("." if names else "") + "error")
        elif name := _public_word(key, public):
            names.append(("." if names else "") + name)
    location = "".join(names) or field
    leaf = _public_word(body_path[-1], public) if body_path else field
    prefix = (f"{operation} 操作的" if operation else "") + (f"字段 {location} 的" if location else "")
    op = event.get("op")
    if op == "!=":
        return prefix + "两次应当不同的结果相同", None, None
    if op in {"in", "not in"}:
        return prefix + ("结果缺少应有的成员" if op == "in" else "结果仍含应当排除的成员"), None, None
    if op in {"<", "<=", ">", ">="}:
        relation = {"<": "小于", "<=": "小于或等于", ">": "大于", ">=": "大于或等于"}[op]
        left, right = _display(obs.get("left"), public, leaf), _display(obs.get("right"), public, leaf)
        if left and right:
            return prefix + f"边界要求左值{relation}右值，本次比较为 {left} 和 {right}", None, None
        return prefix + f"边界比较失败，要求左值{relation}右值", None, None
    if obs.get("kind") == "fields":
        if side in ("left", "right"):
            other = "right" if side == "left" else "left"
            missing = [_public_word(k, public) for k in obs.get(side + "_only", ())[:5]]
            extra = [_public_word(k, public) for k in obs.get(other + "_only", ())[:5]]
            detail = "，".join(label + "、".join(filter(None, keys))
                              for label, keys in (("缺少 ", missing), ("多出 ", extra)) if any(keys))
            if detail:
                return prefix + "返回字段不符，" + detail, None, None
            if all(type(obs.get(k)) is int for k in ("left","right")) and obs["left"] != obs["right"]:
                return prefix + "返回对象字段数量不符", f"{obs[side]} 个字段", f"{obs[other]} 个字段"
        return prefix + "返回对象的字段集合不符", None, None
    if obs.get("kind") == "values" and all(isinstance(obs.get(k), dict) for k in ("left", "right")):
        if side in ("left", "right"):
            other = "right" if side == "left" else "left"
            expected, actual = _display(obs[side], public, leaf), _display(obs[other], public, leaf)
            if expected != actual and (expected is not None or actual is not None):
                if http and tuple(path) == (0,):
                    return (f"{operation} " if operation else "") + "HTTP 状态码不符", expected, actual
                return prefix + "返回值与期望不符", expected, actual
        else:
            left, right = _display(obs["left"], public, leaf), _display(obs["right"], public, leaf)
            if left and right and left != right:
                return prefix + f"两边结果应相同，实际分别为 {left} 和 {right}", None, None
        kinds = (obs["left"].get("kind"), obs["right"].get("kind"))
        if kinds == ("text", "text"):
            return prefix + "两段文本应相同，实际内容不同", None, None
        if "mapping" in kinds:
            return prefix + "返回对象内容不符", None, None
        if "sequence" in kinds:
            return prefix + "列表内容或顺序不符", None, None
        return prefix + "比较结果不一致", None, None
    if event.get("error") == "KeyError" and field:
        return f"返回的数据缺少字段 {field}", None, None
    return _cause(event.get("error")) or "该步骤的断言失败，运行器没有记录可比较的操作数", None, None


def _custom_event(detail):
    observed = comparison_event(detail)
    if observed:
        return observed
    event = {}
    detail = detail.strip().removeprefix(":").strip().removeprefix("AssertionError:").strip()
    # A custom runner may exercise several inputs for one business rule.
    # Recover their observations without exposing the runner's private names.
    grouped = []
    for part in re.split(r" \| (?=[A-Za-z_]\w*: )", detail[:32768], maxsplit=7):
        label = re.match(r"(?:[A-Za-z_]\w*: )+", part)
        if label and (observed := comparison_event(part[label.end():])):
            grouped.append(observed)
    if grouped:
        return grouped[0] if len(grouped) == 1 else {"comparisons": grouped}
    match = re.fullmatch(r"expected (.+?)(?:; received |, got )(.+)", detail)
    if match and len(detail) < 6000:
        try:
            expected, actual = (ast.literal_eval(part) for part in match.groups())
            return {"op": "==", "observation": difference(actual, expected), "expected_side": "right"}
        except (ValueError, SyntaxError, RecursionError, OverflowError):
            pass
    status = re.match(r"([\w-]+): expected HTTP ([1-5]\d\d), got ([1-5]\d\d)\b", detail)
    if status:
        return {"op": "==", "observation": difference(int(status[3]), int(status[2])), "expected_side": "right",
                "operation": status[1]}
    kind = re.match(r"(\w+(?:Error|Expired))\b", detail)
    if kind:
        event["error"] = kind[1]
    return event


def _runner_events(output, known):
    rows = {}
    seen = set()
    tracking = False
    for line in output.splitlines():
        if line == "SHISHAN_CASE_TRACKING":
            tracking = True
        match = re.match(r"^(START|PASS|FAIL|ERROR|BLOCKED) ([A-Za-z0-9_]+)(?=[\s:]|$)(.*)$", line)
        if not match or match[2] not in known:
            continue
        state, name, detail = match.groups()
        seen.add(name)
        if state != "START":
            status = {"PASS": "passed", "FAIL": "failed", "ERROR": "failed", "BLOCKED": "not_run"}[state]
            rows[name] = status, _custom_event(detail)
    return rows, seen, set(known) if tracking else set()


def _pytest_events(path, known):
    rows, started, collected = {}, set(), set()
    collection_error = False
    if path.is_file():
        with path.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue  # A timeout can interrupt the last write.
                if not isinstance(row, dict):
                    continue
                if row.get("event") == "collected" and isinstance(row.get("ids"), list):
                    collected.update(name for name in row["ids"] if isinstance(name, str) and name in known)
                elif row.get("event") == "collection_error":
                    collection_error = True
                name = row.get("check")
                if not isinstance(name, str) or name not in known:
                    continue
                if row.get("event") == "start":
                    started.add(name)
                elif row.get("event") == "result":
                    phase, outcome = row.get("phase"), row.get("outcome")
                    if phase not in ("setup", "call", "teardown") or outcome not in ("passed", "failed", "skipped"):
                        continue
                    if (phase == "setup" and outcome != "passed") or outcome == "skipped":
                        rows[name] = "not_run", row
                    elif phase == "call":
                        rows[name] = outcome, row
                    elif phase == "teardown" and outcome == "failed":
                        if name not in rows or rows[name][0] == "passed":
                            rows[name] = "failed", row
                        else:
                            rows[name][1]["cleanup_failed"] = True
    return rows, started, set(known) if collection_error else collected


def build_feedback(problem: ProblemSpec, output: str, counts: tuple[int, int, int], *,
                   events_path: Path | None = None, timed_out=False, unavailable=False,
                   passed_checks: set[str] | None = None) -> JudgeFeedback:
    total, passed_count, failed_count = counts
    known = {p.check: p.criterion for p in problem.assessment_points}
    rows, started, planned = (_pytest_events(events_path, known) if events_path is not None else
                              _runner_events(output, known))
    if passed_checks is not None:
        passed_checks.update(name for name, (status, _) in rows.items() if status == "passed")
    if events_path is not None and known and (planned or rows):
        # pytest's terminal counts also include collection and teardown errors.
        # Only actual test reports describe the results of individual business checks.
        total = passed_count = failed_count = 0
    public = public_feedback_contract(problem)
    groups = Counter()
    passed = 0
    for name, (status, row) in rows.items():
        if status == "passed":
            passed += 1
            continue
        if status == "not_run":
            reason = _cause(row.get("error"))
            expected = actual = None
            if row.get("outcome") == "skipped":
                symptom = "运行器跳过了本项"
            elif row.get("observation"):
                symptom, expected, actual = _symptom(row, public)
                symptom = "前置步骤未完成，" + symptom
            else:
                symptom = "前置步骤未完成" + ("，" + reason if reason else "")
        else:
            symptom, expected, actual = _symptom(row, public)
            # This human-authored business rule identifies the failed scenario even
            # when the runner could not observe an operand. Never publish a test ID.
            contract = known[name].rstrip("。")
            symptom = (contract or problem.category or "业务流程") + "。" + symptom
            if row.get("phase") == "teardown":
                symptom = contract + "。业务检查已完成，清理步骤失败"
        if status == "not_run" and known[name]:
            symptom = known[name].rstrip("。") + "。" + symptom
        groups[status, symptom, expected, actual] += 1

    completed = len(rows)
    goal = max(len(known), total, passed_count + failed_count, completed)
    # Some older/custom runners have only an aggregate marker, or report labels
    # for part of a run. Preserve those real counts without guessing their names.
    anonymous_pass = min(goal - completed, max(0, passed_count - passed))
    anonymous_fail = min(goal - completed - anonymous_pass,
                         max(0, failed_count - (completed - passed)))
    passed += anonymous_pass
    if anonymous_fail:
        groups["failed", "运行器记录了失败，未提供可定位的业务明细", None, None] += anonymous_fail
    missing = goal - completed - anonymous_pass - anonymous_fail
    not_started = missing if unavailable else min(missing, len(planned - started - rows.keys()))
    if not_started:
        label = "判题前置条件未满足，检查未启动" if unavailable else "运行结束前尚未开始这些检查"
        groups["not_run", label, None, None] += not_started
    if missing > not_started:
        groups["unconfirmed", "运行结束前尚未取得最终判定", None, None] += missing - not_started
    order = {"failed": 0, "not_run": 1, "unconfirmed": 2}
    feedback_groups = [FeedbackGroup(status=status, symptom=description, count=count, expected=want, actual=got)
                       for (status, description, want, got), count in groups.items()]
    feedback_groups.sort(key=lambda g: (order[g.status], g.symptom, g.expected or "", g.actual or ""))
    totals = Counter()
    for group in feedback_groups:
        totals[group.status] += group.count
    notes = []
    if timed_out:
        notes.append("判题达到时限。报告包含停止前已取得的结果。")
    cleanup_failures = sum(bool(row.get("cleanup_failed")) for _, row in rows.values())
    if cleanup_failures:
        notes.append(f"其中 {cleanup_failures} 个场景的清理步骤也发生错误。")
    if totals["failed"] and rows:
        notes.append("每条列出未通过的业务约定和本次观察到的偏差。一个场景中，后续步骤依赖的前置操作失败时，报告停在该步骤。")
    if not goal:
        notes.append("运行器没有给出可核实的检查数量。")
    return JudgeFeedback(total=goal, passed=passed, failed=totals["failed"], not_run=totals["not_run"],
                         unconfirmed=totals["unconfirmed"], notes=notes, groups=feedback_groups)


def public_judge(result: JudgeResult) -> JudgeResult:
    summary = result.summary
    if not re.fullmatch(r"(?:PASS|FAIL) \(\d+/\d+ hidden tests passed, \d+ms\)|TIMEOUT after \d+s|"
                        r"评测项数量不符：题面 \d+ 项，实际执行 \d+ 项|Judge suite missing|判题进程未能启动", summary):
        summary = f"{'PASS' if result.passed else 'FAIL'} ({result.tests_passed}/{result.tests_total})"
    return result.model_copy(update={"stdout": "", "stderr": "", "feedback": result.public_feedback(), "summary": summary})


def feedback_data(attempt):
    return attempt.judge_result.public_feedback().model_dump(exclude_none=True) if attempt and attempt.judge_result else None


def public_run_dump(run, *, exclude=None):
    data = run.model_dump(exclude=exclude)
    for attempt, rendered in zip(run.attempts, data.get("attempts", [])):
        if rendered.get("judge_result") is not None:
            rendered["judge_result"] = public_judge(attempt.judge_result).model_dump()
    return data


def previous_feedback(run, problem_id, attempt_number):
    if attempt_number > 1:
        prior = next((a for a in reversed(run.attempts) if a.problem_id == problem_id
                      and a.attempt_number == attempt_number - 1), None)
        if prior and prior.judge_result and not prior.passed:
            return prior.judge_result.public_feedback()
    return None
