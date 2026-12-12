"""Global configuration and benchmark constants for 后端马拉松 (Backend Marathon)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TypedDict

ROOT_DIR = Path(__file__).resolve().parent.parent
PROBLEMS_DIR = ROOT_DIR / "problems"
JUDGE_SUITES_DIR = ROOT_DIR / "judge_suites"
GOLDEN_PATCHES_DIR = ROOT_DIR / "golden_patches"
TEMP_RESULTS_DIR = ROOT_DIR / "temp_results"
SANDBOXES_DIR = ROOT_DIR / "runtime_sandboxes"
DATA_DIR = ROOT_DIR / "data"
CONFIG_DIR = ROOT_DIR / "config"
EXPORTS_DIR = ROOT_DIR / "exports" / "videos"
COVERS_DIR = ROOT_DIR / "exports" / "covers"
SHARED_NODE_MODULES = ROOT_DIR / "shared_node_modules" / "node_modules"
UPSTREAM_CACHE_DIR = ROOT_DIR / "_upstream_cache"
DB_PATH = DATA_DIR / "arena.db"
MANIFEST_PATH = DATA_DIR / "problems_manifest.json"

# Each entry is one available repair round, in order.
TIER_SCORE_MAP: dict[str, dict[int, float]] = {
    "bronze":  {1: 3.0, 2: 2.0, 3: 1.0},
    "silver":  {1: 5.0, 2: 4.0, 3: 3.0},
    "gold":    {1: 7.0, 2: 6.0, 3: 5.0},
    "diamond": {1: 10.0, 2: 9.0, 3: 8.0, 4: 7.0},
    "king":    {1: 15.0, 2: 14.0, 3: 13.0, 4: 12.0, 5: 11.0},
}

MAX_ATTEMPTS_PER_PROBLEM = max(map(len, TIER_SCORE_MAP.values()))
PROBLEMS_PER_TIER = 3
FULL_PROBLEM_COUNT = PROBLEMS_PER_TIER * len(TIER_SCORE_MAP)
MAX_TOTAL_SCORE = PROBLEMS_PER_TIER * sum(table[1] for table in TIER_SCORE_MAP.values())
# The public fallback for clients that omit the tier follows the silver table.
ATTEMPT_SCORE_MAP = TIER_SCORE_MAP["silver"]


def max_attempts_for_tier(tier: str) -> int:
    return len(TIER_SCORE_MAP[tier])


class RankThreshold(TypedDict):
    tier: str
    label: str
    min_score: int
    requires_full_clear: bool
    required_clears: int
    rule: str


_RANK_FLOORS = {"god": 105, "s": 90, "a": 75, "b": 45, "c": 24, "d": 0}


def _rank_threshold(tier: str, floor: int) -> RankThreshold:
    required = FULL_PROBLEM_COUNT if tier == "god" else 0
    rule = f"总分 ≥ {floor}"
    if required:
        rule = f"正式测评 {required} 题全部通过，且{rule}"
    elif tier == "d":
        rule = f"总分 < {_RANK_FLOORS['c']}"
    return {"tier": tier, "label": tier.upper(), "min_score": floor,
            "requires_full_clear": bool(required), "required_clears": required, "rule": rule}


RANK_THRESHOLDS = [_rank_threshold(tier, floor) for tier, floor in _RANK_FLOORS.items()]


def score_for_attempt(tier: str | None, attempt_number: int) -> float:
    """Return weighted points awarded for passing a problem of `tier` on `attempt_number`."""
    table = TIER_SCORE_MAP.get(normalize_tier(tier) or "", ATTEMPT_SCORE_MAP)
    return float(table.get(int(attempt_number), 0.0))


def max_score_for_tier(tier: str | None) -> float:
    return score_for_attempt(tier, 1)


def max_score_for_problems(problems: list[object]) -> float:
    total = 0.0
    for p in problems:
        t = getattr(p, "tier", None) if not isinstance(p, dict) else p.get("tier")
        total += max_score_for_tier(t)
    return round(total, 2)


def format_score(val: float | int | None) -> str:
    """Format score cleanly: 120.0 -> '120', 4.5 -> '4.5', 0 -> '0'."""
    if val is None:
        return "0"
    f = round(float(val), 2)
    if abs(f - round(f)) < 1e-6:
        return str(int(round(f)))
    return f"{f:g}"

TIER_ORDER = ["bronze", "silver", "gold", "diamond", "king"]

TIER_META = {
    "bronze": {"name_zh": "菜鸟", "name_en": "Novice", "order": 1, "color": "#cd7f32", "badge": "🌱"},
    "silver": {"name_zh": "入门", "name_en": "Beginner", "order": 2, "color": "#c0c0c0", "badge": "🔰"},
    "gold": {"name_zh": "进阶", "name_en": "Intermediate", "order": 3, "color": "#ffd700", "badge": "⚡"},
    "diamond": {"name_zh": "精通", "name_en": "Expert", "order": 4, "color": "#38bdf8", "badge": "💎"},
    "king": {"name_zh": "宗师", "name_en": "Master", "order": 5, "color": "#f43f5e", "badge": "👑"},
}

TIER_ALIASES = {
    "bronze": "bronze", "novice": "bronze", "菜鸟": "bronze",
    "silver": "silver", "beginner": "silver", "入门": "silver",
    "gold": "gold", "intermediate": "gold", "进阶": "gold",
    "diamond": "diamond", "expert": "diamond", "精通": "diamond",
    "king": "king", "master": "king", "宗师": "king",
}


def normalize_tier(tier: str | None) -> str | None:
    """Normalize Chinese/English tier names or internal IDs to canonical tier ID."""
    if not tier:
        return None
    key = tier.strip().lower()
    return TIER_ALIASES.get(key, TIER_ALIASES.get(tier.strip(), key))

DEFAULT_JUDGE_TIMEOUT_SECONDS = int(os.environ.get("SHISHAN_JUDGE_TIMEOUT", "45"))
DEFAULT_AGENT_TIMEOUT_SECONDS = int(os.environ.get("SHISHAN_AGENT_TIMEOUT", "180"))


def compute_rank_title(cleared_count: int, total_score: float, completed_all: bool) -> dict[str, str]:
    """Grade the score, reserving GOD for a completed official full-bank run."""
    score = max(0.0, float(total_score or 0.0))
    for band in RANK_THRESHOLDS:
        if score < band["min_score"]:
            continue
        if band["requires_full_clear"] and (not completed_all or cleared_count != band["required_clears"]):
            continue
        return {"tier": band["tier"], "tier_zh": band["label"], "title": band["label"]}
    raise RuntimeError("rank thresholds must include the zero-score tier")


def ensure_directories() -> None:
    for p in (
        PROBLEMS_DIR,
        JUDGE_SUITES_DIR,
        GOLDEN_PATCHES_DIR,
        TEMP_RESULTS_DIR,
        SANDBOXES_DIR,
        DATA_DIR,
        CONFIG_DIR,
        EXPORTS_DIR,
        COVERS_DIR,
    ):
        p.mkdir(parents=True, exist_ok=True)
