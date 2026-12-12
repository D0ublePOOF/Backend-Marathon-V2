"""Standalone pytest plugin injected into the disposable judge process."""

import ast
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

import pytest
from judge_observation import comparison_event, difference


_comparison = None


def _emit(**data):
    with open(os.environ["SHISHAN_JUDGE_EVENTS"], "a", encoding="utf8") as stream:
        stream.write(json.dumps(data, ensure_ascii=True) + "\n")


def _name(nodeid):
    return nodeid.split("::", 1)[-1]


def pytest_collection_modifyitems(items):
    _emit(event="collected", ids=[_name(item.nodeid) for item in items])


def pytest_collectreport(report):
    if report.failed:
        _emit(event="collection_error")


def pytest_runtest_logstart(nodeid, location):
    global _comparison
    _comparison = None
    _emit(event="start", check=_name(nodeid))


@pytest.hookimpl(tryfirst=True)
def pytest_assertrepr_compare(config, op, left, right):
    global _comparison
    if op in {"==", "!="}:
        frame = sys._getframe()
        while frame is not None:
            filename = frame.f_code.co_filename
            if "__hidden_judge__" in Path(filename).parts:
                try:
                    _comparison = (filename, frame.f_lineno, op, difference(left, right))
                except (ValueError, TypeError, ArithmeticError, RecursionError):
                    # Non-JSON values can define unusual comparisons. Leave
                    # their original pytest outcome intact.
                    _comparison = None
                break
            frame = frame.f_back


@lru_cache(maxsize=64)
def _source_assertions(filename):
    tree = ast.parse(Path(filename).read_text(encoding="utf-8-sig"))
    return [node for node in ast.walk(tree) if isinstance(node, ast.Assert)]


def _expected(expr):
    try:
        ast.literal_eval(expr)
        return True
    except (ValueError, SyntaxError, TypeError):
        pass
    return isinstance(expr, ast.Name) and expr.id.lower() in {"expected", "want", "wanted"}


def _orientation(entry, op):
    # Don't assume which operand is the expected value for comparisons between two live responses.
    try:
        nodes = _source_assertions(str(entry.path))
        at = entry.lineno + 1
        operations = [c for a in nodes if a.lineno <= at <= a.end_lineno for c in ast.walk(a.test)
                      if isinstance(c, ast.Compare) and len(c.ops) == 1
                      and isinstance(c.ops[0], ast.Eq if op == "==" else ast.NotEq)]
        sides = {side for c in operations for side, value in (("left", c.left), ("right", c.comparators[0]))
                 if _expected(value)}
        return sides.pop() if len(sides) == 1 else ""
    except (OSError, SyntaxError, UnicodeError, ValueError):
        return ""


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    global _comparison
    outcome = yield
    report = outcome.get_result()
    event = {"event": "result", "check": _name(item.nodeid), "phase": report.when, "outcome": report.outcome}
    if call.excinfo:
        exc = call.excinfo.value
        event["error"] = type(exc).__name__
        captured = comparison_event(exc.args[0]) if isinstance(exc, AssertionError) and exc.args else None
        if captured:
            event.update(captured)
        elif isinstance(exc, AssertionError) and _comparison:
            filename, line, op, observation = _comparison
            entry = call.excinfo.traceback[-1]
            if Path(entry.path) == Path(filename) and entry.lineno + 1 == line:
                event.update(op=op, observation=observation, expected_side=_orientation(entry, op))
        elif isinstance(exc, KeyError) and exc.args and isinstance(exc.args[0], str):
            event["field"] = exc.args[0][:60]
    _comparison = None
    _emit(**event)
