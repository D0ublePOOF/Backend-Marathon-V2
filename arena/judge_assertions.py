"""Capture the operands of a failed business check inside the disposable judge copy."""

import ast
from pathlib import Path


_OPS = {ast.Eq: "==", ast.NotEq: "!=", ast.Is: "is", ast.IsNot: "is not",
        ast.In: "in", ast.NotIn: "not in", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}


def _expected(node):
    if isinstance(node, ast.Name):
        return node.id.lower() in {"expected", "want", "wanted"} or node.id.startswith("expected_")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "expected":
        return True
    try:
        ast.literal_eval(node)
        return True
    except (ValueError, TypeError, SyntaxError):
        return False


def _field(node):
    names = []
    while isinstance(node, ast.Subscript):
        if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, (str, int)):
            names.append(node.slice.value)
        node = node.value
    return list(reversed(names))[:6]


def _operation(node):
    # Only names of operations in the public contract can appear in the final report.
    for call in ast.walk(node):
        if isinstance(call, ast.Call):
            name = call.func.attr if isinstance(call.func, ast.Attribute) else getattr(call.func, "id", "")
            if name in {"send", "call", "request", "command", "successful", "ok", "post", "get", "put", "delete"}:
                for arg in call.args[:3]:
                    if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                            and arg.value not in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"}):
                        return arg.value
    return ""


class _Assertions(ast.NodeTransformer):
    def visit_Assert(self, node):
        test = node.test
        if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And):
            # Equivalent short circuit: a later operand is never evaluated after a failure.
            return [item for value in test.values for item in self.rewrite(value, node.msg)]
        return self.rewrite(test, node.msg)

    def rewrite(self, test, original_message):
        if not isinstance(test, ast.Compare) or len(test.ops) != 1 or type(test.ops[0]) not in _OPS:
            return [ast.Assert(test=test, msg=original_message)]
        left, right = test.left, test.comparators[0]
        left_known, right_known = _expected(left), _expected(right)
        expectation = ("left" if left_known else "right") if left_known != right_known else ""
        field = _field(right if expectation == "left" else left)
        op = _OPS[type(test.ops[0])]
        left_name, right_name = "_arena_compare_left", "_arena_compare_right"
        test.left = ast.NamedExpr(ast.Name(left_name, ast.Store()), left)
        test.comparators = [ast.NamedExpr(ast.Name(right_name, ast.Store()), right)]
        detail = ast.Call(ast.Name("_arena_comparison_detail", ast.Load()), [
            ast.Constant(op), ast.Name(left_name, ast.Load()), ast.Name(right_name, ast.Load()),
            ast.Constant(expectation), ast.List([ast.Constant(x) for x in field], ast.Load()),
            ast.Constant(_operation(test)), ast.Call(ast.Name("locals", ast.Load()), [], []),
        ], [])
        return [ast.Assert(test=test, msg=detail)]


def instrument_suite(directory: Path) -> None:
    """Rewrite only the maintainer's copied tests. Each comparison evaluates its operands once."""
    for path in directory.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        if not any(isinstance(node, ast.Assert) for node in ast.walk(tree)):
            continue
        _Assertions().visit(tree)
        pos = 1 if ast.get_docstring(tree, clean=False) is not None else 0
        while pos < len(tree.body) and isinstance(tree.body[pos], ast.ImportFrom) and tree.body[pos].module == "__future__":
            pos += 1
        tree.body.insert(pos, ast.ImportFrom("judge_observation",
                         [ast.alias("comparison_detail", "_arena_comparison_detail")], 0))
        path.write_text(ast.unparse(ast.fix_missing_locations(tree)) + "\n", encoding="utf-8")
