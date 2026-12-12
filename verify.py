"""Verify all payload files, historical Windows digests and score arithmetic with Python 3.11."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parent
SCALE = {"B": (3, 2, 1), "S": (5, 4, 3), "G": (7, 6, 5), "D": (10, 9, 8, 7), "K": (15, 14, 13, 12, 11)}


def require(condition, reason):
    if not condition:
        raise SystemExit(f"[FAIL] {reason}")


def read(path):
    return json.loads((ROOT / path).read_bytes())


def tree(path):
    root = ROOT / path
    files = (
        x.relative_to(root)
        for x in root.rglob("*")
        if x.is_file()
        and x.suffix not in {".pyc", ".pyo", ".class", ".o", ".exe", ".log", ".db"}
        and not set(x.relative_to(root).parts)
        & {"__pycache__", ".pytest_cache", "node_modules", ".git", "target", "build", "bin", "obj"}
    )
    ordered = sorted(files, key=lambda p: PureWindowsPath(*p.parts))
    digest = hashlib.sha256()
    for rel in ordered:
        digest.update(rel.as_posix().encode("utf8") + b"\0")
        digest.update((root / rel).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest(), len(ordered)


def verify_files():
    index = ROOT / "SHA256SUMS"
    seen = set()
    for item in index.read_text("utf8").splitlines():
        expected, name = item.split("  ", 1)
        p = ROOT / name
        require(p.resolve().is_relative_to(ROOT) and p.is_file() and name not in seen, name)
        require(hashlib.sha256(p.read_bytes()).hexdigest() == expected, name)
        seen.add(name)
    print(f"[OK] {len(seen)} release files")


def verify_bank():
    bank = read("catalog.json")
    manifest = read("data/problems_manifest.json")
    references = read("data/reference_answers.json")
    codes = [p["code"] for p in bank]
    require(codes == [f"{k}{n}" for k in SCALE for n in range(1, 4)], "15 unique problem codes")
    require(set(manifest) == set(references) == {p["slug"] for p in bank}, "catalog")
    for p in bank:
        code = p["code"]
        slug = p["slug"]
        ref = references[slug]
        require(tree(p["problem"]) == (manifest[slug], p["files"]), code + " starter")
        require(manifest[slug] == ref["repo_sha256"], code + " manifest")
        for kind, label in [("tests", "judge"), ("solution", "patch")]:
            require(tree(p[kind])[0] == ref[label + "_sha256"], code + " " + label)
        notes = read(f"prompts/{code}.json")
        require(len(notes) == len(ref["prompt_sha256"]) == len(SCALE[code[0]]), code + " rounds")
        for i, note in enumerate(notes):
            payload = (
                "{template_version}\n---SYSTEM---\n{system_prompt}\n---USER---\n{user_prompt}".format(
                    **note
                )
            )
            sha = hashlib.sha256(payload.encode("utf8")).hexdigest()
            require(
                i + 1 == note["attempt_number"] and sha == note["sha256"] == ref["prompt_sha256"][i],
                code + " prompts",
            )
        require(
            (ROOT / f"prompts/{code}.md").read_text("utf8").strip() == notes[0]["user_prompt"].strip(),
            code + " preview",
        )
        require(
            ref["assessment_point_count"] == p["checks"] and p["max_points"] == SCALE[code[0]][0],
            code + " metadata",
        )
        print(f"[OK] {code} starter, prompts, tests and solution")
    return codes


def title(cleared, points):
    if cleared == 15 and points >= 105:
        return "GOD"
    return next(
        name for limit, name in ((90, "S"), (75, "A"), (45, "B"), (24, "C"), (0, "D")) if points >= limit
    )


def verify_ranking(codes):
    snap = read("leaderboard.json")
    table, detail = snap["ranking"], snap["by_problem"]
    for name, expected in (("leaderboard.csv", table), ("scores.csv", detail)):
        with (ROOT / name).open("r", encoding="utf-8-sig", newline="") as handle:
            values = list(csv.DictReader(handle))
        require(
            values == [{k: "" if v is None else str(v) for k, v in row.items()} for row in expected],
            name,
        )
    require(len(table) == 12 and len(detail) == len(table) * len(codes), "snapshot size")
    require(
        table
        == sorted(
            table, key=lambda r: (-r["points"], -r["cleared"], r["files_changed"], r["lines_changed"])
        ),
        "order",
    )
    for idx, r in enumerate(table, 1):
        items = [p for p in detail if p["rank"] == idx]
        require(
            r["rank"] == idx and len(items) == len(codes) and set(codes) == {p["code"] for p in items},
            f"rank {idx}",
        )
        for p in items:
            scale = SCALE[p["code"][0]]
            n = p["passed_round"]
            require(
                p["contestant"] == r["contestant"] and p["attempts"] == (n or len(scale)),
                p["code"] + " identity/attempts",
            )
            require(p["score"] == (scale[n - 1] if n else 0), p["code"] + " points")
        score = sum(p["score"] for p in items)
        passed = sum(p["passed_round"] is not None for p in items)
        first = sum(p["passed_round"] == 1 for p in items)
        require(
            [r["points"], r["cleared"], r["first_try"], r["title"]]
            == [score, passed, first, title(passed, score)],
            r["contestant"],
        )
    print(f"[OK] {len(table)} leaderboard entries and {len(detail)} per-problem scores")


if __name__ == "__main__":
    verify_files()
    verify_ranking(verify_bank())
