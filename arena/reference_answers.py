"""Published, content-free descriptions of the official repairs."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from arena.catalog import compute_dir_sha256
from arena.config import DATA_DIR, GOLDEN_PATCHES_DIR, JUDGE_SUITES_DIR
from arena.models import ProblemSpec
from arena.prompt_engine import build_attempt_prompt
from arena.sandbox import reference_answer_info

REFERENCE_MANIFEST = DATA_DIR / "reference_answers.json"


def measure_reference(problem: ProblemSpec) -> dict:
    return {
        "repo_sha256": problem.repo_sha256,
        "patch_sha256": compute_dir_sha256(GOLDEN_PATCHES_DIR / problem.id)[0],
        "judge_sha256": compute_dir_sha256(JUDGE_SUITES_DIR / problem.id)[0],
        "prompt_sha256": [build_attempt_prompt(problem, n).sha256 for n in range(1, problem.max_attempts + 1)],
        "assessment_point_count": problem.assessment_point_count,
        "answer": reference_answer_info(problem),
    }


def publish_reference_manifest(problems: list[ProblemSpec]) -> None:
    entries = {p.id: measure_reference(p) for p in problems}
    REFERENCE_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=REFERENCE_MANIFEST.parent, delete=False) as staged:
        filename = Path(staged.name)
    try:
        filename.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        filename.replace(REFERENCE_MANIFEST)
    finally:
        filename.unlink(missing_ok=True)


def read_reference_manifest() -> dict:
    return json.loads(REFERENCE_MANIFEST.read_text(encoding="utf8"))
