"""Pydantic data models for 后端马拉松 (Backend Marathon)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, Field, computed_field

from arena.config import FULL_PROBLEM_COUNT, MAX_TOTAL_SCORE, max_attempts_for_tier

RunMode = Literal["full", "tier", "single_problem"]


def normalize_run_mode(value: str) -> RunMode:
    if value in ("full", "gauntlet"):
        return "full"
    if value == "tier":
        return "tier"
    if value == "single_problem":
        return "single_problem"
    raise ValueError("评测范围须为 full、tier 或 single_problem")


RequestedRunMode = Annotated[RunMode, BeforeValidator(normalize_run_mode)]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AssessmentPoint(BaseModel):
    check: str
    criterion: str
    challenge: bool = False
    mechanism: str = ""


class ProblemSpec(BaseModel):
    id: str
    code: str  # e.g. B1, S2, G3, D1, K3
    tier: Literal["bronze", "silver", "gold", "diamond", "king"]
    tier_zh: str
    order_index: int
    title: str
    category: str
    tech_stack: str
    runtime: Literal["python", "node", "java", "rust", "cpp", "dotnet", "polyglot"] = "python"
    timeout_seconds: int | None = None
    difficulty_tags: list[str] = Field(default_factory=list)
    upstream_sources: list[dict[str, str]] = Field(default_factory=list)
    background: str
    symptoms: list[str]
    acceptance_criteria: list[str]
    assessment_points: list[AssessmentPoint] = Field(default_factory=list)
    retry_focus: list[list[str]] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    public_test_cmd: list[str]
    hidden_test_cmd: list[str]
    entry_files_hint: list[str] = Field(default_factory=list)
    repo_dir: str = ""
    repo_sha256: str = ""
    file_count: int = 0

    @computed_field
    @property
    def max_attempts(self) -> int:
        return max_attempts_for_tier(self.tier)

    @computed_field
    @property
    def assessment_point_count(self) -> int:
        return len(self.assessment_points)


class FeedbackGroup(BaseModel):
    status: Literal["failed", "not_run", "unconfirmed"]
    symptom: str
    count: int
    expected: str | None = None
    actual: str | None = None


class JudgeFeedback(BaseModel):
    total: int
    passed: int
    failed: int
    not_run: int = 0
    unconfirmed: int = 0
    notes: list[str] = Field(default_factory=list)
    groups: list[FeedbackGroup] = Field(default_factory=list)

    def text(self) -> str:
        lines = [f"共 {self.total} 项，通过 {self.passed} 项，失败 {self.failed} 项，"
                 f"未执行 {self.not_run} 项，结果待确认 {self.unconfirmed} 项。"]
        labels = {"failed": "失败", "not_run": "未执行", "unconfirmed": "未确认"}
        for group in self.groups:
            line = f"- {labels[group.status]} {group.count} 项，{group.symptom}"
            if group.expected is not None:
                line += f"，预期 {group.expected}"
            if group.actual is not None:
                line += f"，实测 {group.actual}"
            lines.append(line)
        return "\n".join([*lines, *self.notes])


class PromptBundle(BaseModel):
    problem_id: str
    template_version: str
    system_prompt: str
    user_prompt: str
    sha256: str
    attempt_number: int | None = None
    judge_feedback: JudgeFeedback | None = None  # Prior submission observations are outside the signed task text.

    @property
    def user_message(self) -> str:
        if self.judge_feedback is None:
            return self.user_prompt
        return self.user_prompt + "\n\n上轮提交的判题反馈\n" + self.judge_feedback.text()


class ContestantConfig(BaseModel):
    id: str
    name: str
    provider: Literal[
        "openai_compatible",
        "anthropic",
        "gemini",
        "external_webhook",
        "builtin_golden",
        "builtin_simulated",
        "builtin_rookie",
    ]
    model: str = ""
    base_url: str = ""
    api_key: str = ""
    temperature: float = 0.2
    max_tool_turns: int = 24
    timeout_seconds: int = 180
    mode: Literal["agent_tools", "single_shot"] = "agent_tools"
    extra_headers: dict[str, str] = Field(default_factory=dict)
    extra_body: dict[str, Any] = Field(default_factory=dict)
    notes: str = ""
    created_at: str = Field(default_factory=utc_now_iso)


class ContestantPublicView(BaseModel):
    id: str
    name: str
    provider: str
    model: str
    base_url: str
    has_api_key: bool
    api_key_masked: str
    temperature: float
    max_tool_turns: int
    timeout_seconds: int
    mode: str
    notes: str
    created_at: str


class DiffStats(BaseModel):
    files_modified: list[str] = Field(default_factory=list)
    files_added: list[str] = Field(default_factory=list)
    files_deleted: list[str] = Field(default_factory=list)
    total_changed_files: int = 0
    lines_added: int = 0
    lines_deleted: int = 0
    diff_preview: str = ""


class JudgeResult(BaseModel):
    passed: bool
    exit_code: int
    tests_total: int = 0
    tests_passed: int = 0
    tests_failed: int = 0
    duration_ms: int = 0
    stdout: str = ""
    stderr: str = ""
    summary: str = ""
    feedback: JudgeFeedback | None = None

    def public_feedback(self) -> JudgeFeedback:
        if self.feedback is not None:
            return self.feedback
        # Historical records can contain only totals and a private output tail.
        total = max(self.tests_total, self.tests_passed + self.tests_failed)
        other = total - self.tests_passed - self.tests_failed
        groups = []
        if self.tests_failed:
            groups.append(FeedbackGroup(status="failed", symptom="这份历史记录只提供可公开的失败数量。", count=self.tests_failed))
        if other:
            groups.append(FeedbackGroup(status="unconfirmed", symptom="原记录没有这部分的判定。", count=other))
        return JudgeFeedback(total=total, passed=self.tests_passed, failed=self.tests_failed, unconfirmed=other,
                             groups=groups, notes=[] if self.passed else ["这份历史记录未保存可公开的逐项诊断。"])


class AttemptRecord(BaseModel):
    run_id: str
    problem_id: str
    problem_code: str
    tier: str
    attempt_number: int
    max_attempts: int = 3  # Archived rounds from the previous edition had three chances.
    prompt_sha256: str
    issued_prompt: PromptBundle | None = None
    retest_run_id: str | None = None
    prompt_identical_verified: bool | None = True
    prompt_sha256_verified: bool | None = None
    passed: bool = False
    score_delta: float = 0.0
    temp_result_dir: str = ""
    original_repo_untouched: bool = True
    diff_stats: DiffStats = Field(default_factory=DiffStats)
    judge_result: JudgeResult | None = None
    agent_summary: str = ""
    tool_calls_count: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    duration_ms: int = 0
    original_duration_ms: int | None = None
    error_message: str = ""
    started_at: str = Field(default_factory=utc_now_iso)
    finished_at: str = ""


class RunRequest(BaseModel):
    contestant_id: str
    mode: RequestedRunMode = "full"
    target_tier: str | None = None
    target_problem_id: str | None = None
    keep_temp_results: bool = True


class RunRecord(BaseModel):
    run_id: str
    contestant_id: str
    contestant_name: str
    provider: str
    model: str
    mode: str
    status: Literal["queued", "running", "completed", "eliminated", "disqualified", "error", "cancelled"] = "queued"
    total_score: float = 0.0
    max_possible_score: float = MAX_TOTAL_SCORE
    cleared_count: int = 0
    total_problems: int = FULL_PROBLEM_COUNT
    first_try_clears: int = 0
    second_try_clears: int = 0
    third_try_clears: int = 0
    fourth_try_clears: int = 0
    fifth_try_clears: int = 0
    eliminated_at_problem: str | None = None
    eliminated_at_tier: str | None = None
    rank_tier: str = "d"
    rank_tier_zh: str = "D"
    rank_title: str = "D"
    total_files_changed: int = 0
    total_lines_changed: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_duration_ms: int = 0
    original_total_duration_ms: int | None = None
    temp_run_dir: str = ""
    all_originals_untouched: bool = True
    all_prompts_identical_verified: bool | None = True
    all_attempt_prompts_verified: bool | None = None
    started_at: str = Field(default_factory=utc_now_iso)
    finished_at: str = ""
    error_message: str = ""
    interrupted_workspace: str = ""
    interrupted_prompt: PromptBundle | None = None
    unsubmitted_prompt_tokens: int = 0
    unsubmitted_completion_tokens: int = 0
    violation_reason: str = ""
    retest_of: str | None = None
    retest_problem_id: str | None = None
    retest_applied: bool = False
    attempts: list[AttemptRecord] = Field(default_factory=list)

    def disqualify(self, reason: str) -> None:
        self.status = "disqualified"
        self.violation_reason = reason
        self.total_score = 0.0
        self.cleared_count = 0
        self.first_try_clears = 0
        self.second_try_clears = 0
        self.third_try_clears = 0
        self.fourth_try_clears = 0
        self.fifth_try_clears = 0
        self.total_files_changed = 0
        self.total_lines_changed = 0
        self.rank_tier = "disqualified"
        self.rank_tier_zh = "违规"
        self.rank_title = "违规终止"

    @computed_field
    @property
    def failed_count(self) -> int:
        if self.status == "disqualified":
            return 0
        passed = {attempt.problem_id for attempt in self.attempts if attempt.passed}
        exhausted = {
            attempt.problem_id for attempt in self.attempts
            if attempt.attempt_number == attempt.max_attempts
        }
        return len(exhausted - passed)

    @computed_field
    @property
    def evaluated_count(self) -> int:
        return self.cleared_count + self.failed_count
