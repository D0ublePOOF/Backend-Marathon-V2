"""Inspect a published task and run the original judge in a disposable directory."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list")
    commands.add_parser("leaderboard")
    for name in ("prompt", "prepare", "check"):
        sub = commands.add_parser(name)
        sub.add_argument("code", type=str.upper)
        if name == "prompt":
            sub.add_argument("--round", type=int, default=1)
        else:
            sub.add_argument("workspace", type=Path)
        if name == "check":
            sub.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    bank = json.loads((ROOT / "catalog.json").read_bytes())
    if args.action == "list":
        for p in bank:
            print(p["code"], p["title"], p["tech_stack"])
        return 0
    if args.action == "leaderboard":
        data = json.loads((ROOT / "leaderboard.json").read_bytes())
        print(data["as_of"])
        for r in data["ranking"]:
            print(
                f"{r['rank']:2d}  {r['points']:3d}/120  {r['cleared']:2d}/15  {r['title']:3s}  {r['contestant']}"
            )
        return 0
    p = next((p for p in bank if p["code"] == args.code), None)
    if p is None:
        parser.error("unrecognized problem code")
    if args.action == "prompt":
        docs = json.loads((ROOT / "prompts" / f"{args.code}.json").read_bytes())
        if args.round not in range(1, len(docs) + 1):
            parser.error("no such round")
        print(docs[args.round - 1]["user_prompt"])
        return 0
    folder = args.workspace.resolve()
    if folder.is_relative_to(ROOT) or ROOT.is_relative_to(folder):
        parser.error("choose a workspace outside this release and not an ancestor of it")
    if args.action == "prepare":
        if folder.exists():
            parser.error("workspace must be new")
        shutil.copytree(ROOT / p["problem"], folder)
        print(folder)
        return 0
    if not folder.is_dir():
        parser.error("missing workspace")
    from arena.catalog import get_problem_by_id
    from arena.judge import evaluate_repaired_repo, run_public_smoke_tests
    from arena.access_guard import check_workspace_tree
    from arena.sandbox import _ignore_copy
    import tempfile

    check_workspace_tree(folder)
    problem = get_problem_by_id(args.code)
    with tempfile.TemporaryDirectory(prefix="marathon-check-") as temp:
        clone = Path(temp) / "repo"
        shutil.copytree(folder, clone, ignore=_ignore_copy)
        result = (run_public_smoke_tests if args.smoke else evaluate_repaired_repo)(clone, problem)
    print(result.summary)
    if not result.passed:
        print((result.stdout or "")[-3000:])
        print((result.stderr or "")[-1800:], file=sys.stderr)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
