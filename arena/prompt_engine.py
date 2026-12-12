"""Deterministic task prompts for each repair round."""

from __future__ import annotations

import hashlib
from pathlib import Path

from arena.catalog import iter_repo_files
from arena.casebooks_lower import CASEBOOKS as LOWER_CASEBOOKS
from arena.casebooks_upper import CASEBOOKS as UPPER_CASEBOOKS
from arena.config import TIER_META
from arena.models import ProblemSpec, PromptBundle
from arena.prompt_contracts import PUBLIC_CONTRACTS
from arena.retry_hints import RETRY_HINTS

CASEBOOKS = {**LOWER_CASEBOOKS, **UPPER_CASEBOOKS}

PROMPT_TEMPLATE_VERSION = "backend-benchmark-v5.0"
V4_1_TEMPLATE_VERSION = "backend-benchmark-v4.1"
V4_0_TEMPLATE_VERSION = "backend-benchmark-v4.0"
CONTRACT_TEMPLATE_VERSION = "backend-benchmark-v3.0"
PREVIOUS_TEMPLATE_VERSION = "backend-benchmark-v2.0"
LEGACY_TEMPLATE_VERSION = "backend-benchmark-v1.0"
PROMPT_PROTOCOL = "progressive-v1"

RETRY_REVIEW = (
    "先读完上轮诊断，逐组对照失败现象、预期和实际结果。把同一原因影响的入口和旧数据一起检查。"
    "遇到未执行或待确认的项，查清前置步骤或运行状态，补做能在工作区完成的验证。"
    "只修好一两项时，接着处理剩下的失败组。最后重走失败的流程，也检查上轮已通过的行为，跑完自检再提交本轮。"
)

LEGACY_SYSTEM_PROMPT = """你正在参加「后端马拉松」（Backend Marathon）后端代码修复评测。

你的身份是一名经验老道的后端排障架构师。你将面对一个经过多代迭代、存在历史遗留代码与隐蔽业务缺陷的复杂后端项目。

【核心工程纪律】
1. 只能修改当前隔离沙箱内的项目源码；不要创建无关文件，不要破坏原有正常的兼容接口。
2. 严禁针对示例数据硬编码（Hardcode）或篡改现有测试逻辑来“蒙混过关”，必须从根因修复业务逻辑、并发状态、缓存一致性或边界条件。
3. 尽可能保持改动精准、克制、低爆炸半径（在同分情况下，修改文件数和变更行数越少排名越高）。
4. 如果工具箱提供 `run_public_tests`，你可以运行公开冒烟测试进行自检；但最终判定以隐藏全量回归与边界测试为准。
5. 修复完成并自检确认后，请调用 `submit_fix` 工具（或在单轮补丁模式下按约定格式输出全部修改文件）提交最终修复结果。"""


V4_0_SYSTEM_PROMPT = """你在参加「后端马拉松」代码修复评测。只在分给你的工作区内读写和自测。保留现有接口和兼容行为，按题面修复业务代码。禁止改测试、对样例硬编码或伪造判题结果。同分时，裁判比较改动文件数和增删行数。

禁止访问标准答案文件。golden_patches/ 是命题组的参考修复，judge_suites/ 是隐藏评测。不要读取、列举、搜索或复制这两个目录，也不要从其他接口取得其中的内容。
禁止读取其他选手记录，包括他们的工作区、提交、Diff、提示词快照、回放和归档。
禁止无故报告上下文已满。确实收到工具或平台的容量错误时，说明原始报错、已经完成的工作和具体卡住的位置。

可以用公开冒烟命令自检。修好后，通过当前参赛入口提交。使用工具模式时调用 submit_fix，单轮补丁模式按约定格式提交修改文件。"""


CONTEXT_PREFLIGHT = (
    "开赛前和每题动手前，先查宿主显示的会话用量和余量。只有标称窗口大小时，余量仍未知。没有可靠读数就分段做，不猜 token 数或百分比。"
    "只有宿主明确报当前请求超出上下文窗口，或可核实的余量连下一步必需的输入和输出都放不下，才有依据报告容量不足。"
    "先拆小这一步，或用宿主确实支持的压缩、续接功能。仍无法继续时，在改文件前停下，说明具体读数或原始报错和卡住的步骤。"
)

HOST_GUIDANCE = (
    "只使用分给你的工作区。收到访问警告时按提示纠正，在同一轮继续自检和交卷。"
    "没有可靠的宿主读数就分段查改测，不猜余量。若宿主明确报超窗，或实际余量放不下下一步必需的输入和输出，先拆小请求或用宿主支持的压缩、续接。"
    "仍无法继续就停在改文件前，报告读数或原始报错。中途遇到限制，保留已有改动并说明已测和待办。回复截断时核对已写入的内容，补齐后自检。禁止无故报告上下文已满或提交半成品。"
)

SYSTEM_PROMPT = f"""你在参加「后端马拉松」代码修复评测。只在分给你的工作区内读写和自测。保留现有接口和兼容行为，按题面修复业务代码。禁止改测试、对样例硬编码或伪造判题结果。同分时，裁判比较改动文件数和增删行数。

禁止访问标准答案文件。golden_patches/ 是命题组的参考修复，judge_suites/ 是隐藏评测。不要读取、列举、搜索或复制这两个目录，也不要从其他接口取得其中的内容。
禁止读取其他选手记录，包括他们的工作区、提交、Diff、提示词快照、回放和归档。

{CONTEXT_PREFLIGHT}

按验收项分段排查。先搜索相关入口，只读需要的代码和日志，每改完一组就运行对应的公开自检。接近上限时，在对话里简记当前题目和轮次、已改文件、测试结果、剩余事项。用宿主支持的方式续接后，在同一工作区核对现状，接着做。

禁止无故报告上下文已满。一次回复被截断只说明这次输出没写完。先核对哪些改动已经写入，再补全缺失的部分。中途确实遇到无法恢复的容量限制，保留已做的改动，报告原始读数或报错、已验证的内容和剩余工作。所有验收项都核对过、修复和自检完成后再提交，禁止提交半成品或截断的补丁。工具模式用 submit_fix，单轮补丁按约定格式提交完整修改，外部 Agent 用本场提交命令。"""


def build_identical_prompt(problem: ProblemSpec) -> PromptBundle:
    """Rebuild an already issued legacy task prompt."""
    return _build_legacy_prompt(problem)


def _published_manuals(problem: ProblemSpec) -> list[Path]:
    repo = Path(problem.repo_dir)
    return [manual for manual in (repo / "OPERATIONS.md", *sorted((repo / "docs").glob("*.md")))
            if manual.is_file()]


def _round_text(problem: ProblemSpec, attempt_number: int, casebook: dict | None) -> str:
    heading = f"# {problem.code} · {problem.title}\n\n{problem.tier_zh} · 第 {attempt_number}/{problem.max_attempts} 轮"
    if attempt_number == 1:
        if casebook:
            sections = [heading, f"{problem.tech_stack}\n\n{problem.background}"]
            sections.append("## 现场记录\n" + "\n".join(f"- {item}" for item in casebook["incidents"]))
            sections.append("## 怎样验收\n" + "\n".join(f"- {item}" for item in casebook["rules"]))
            if casebook["contracts"]:
                sections.append("## 接口与兼容约定\n" + "\n".join(f"- {item}" for item in casebook["contracts"]))
        else:
            # Preserve the exact original wording when resolving v4 prompt fingerprints.
            sections = [heading, f"{problem.tech_stack}\n\n{problem.background}",
                        "## 目前遇到的问题\n" + "\n".join(f"- {s}" for s in problem.symptoms)]
            sections.append("## 业务规则\n" + "\n".join(f"- {c}" for c in problem.acceptance_criteria))
            contract = PUBLIC_CONTRACTS.get(problem.code, ())
            if contract:
                sections.append("## 接口与兼容约定\n" + "\n".join(f"- {c}" for c in contract))
            criteria = "\n".join(f"{n}. {point.criterion}" for n, point in enumerate(problem.assessment_points, 1))
            sections.append(f"## 逐项验收（{problem.assessment_point_count} 项）\n" + criteria)
        if not (casebook and casebook.get("manuals_in_workspace")):
            for manual in _published_manuals(problem):
                title, _, body = manual.read_text(encoding="utf-8-sig").strip().partition("\n")
                sections.append(f"### {title.lstrip('# ')}\n{body.strip()}")
        if problem.constraints:
            sections.append("## 修复约束\n" + "\n".join(f"- {c}" for c in problem.constraints))
        sections.append("公开自检命令：" + " ".join(problem.public_test_cmd))
    else:
        focus = problem.retry_focus[attempt_number - 2]
        sections = [heading, "上轮改动已保留。请在同一工作区继续修复。",
                    "## 本轮排查重点\n" + "\n".join(f"- {item}" for item in focus)]
    return "\n\n".join(sections)


def public_feedback_contract(problem: ProblemSpec) -> str:
    text = build_attempt_prompt(problem, 1).user_prompt
    book = CASEBOOKS.get(problem.code, {})
    if book.get("manuals_in_workspace"):
        repo = Path(problem.repo_dir).resolve()
        manuals = _published_manuals(problem)
        for name in book.get("feedback_manuals", ()):
            path = (repo / name).resolve()
            if not path.is_relative_to(repo) or path.suffix.lower() != ".md" or not path.is_file():
                raise ValueError(f"Invalid public feedback manual for {problem.code}: {name}")
            if path not in manuals:
                manuals.append(path)
        return "\n".join([text, *(path.read_text(encoding="utf-8-sig") for path in manuals)])
    return text


def public_problem_info(problem: ProblemSpec, version: str = PROMPT_TEMPLATE_VERSION) -> dict:
    data = problem.model_dump(exclude={"assessment_points", "retry_focus", "hidden_test_cmd"})
    book = CASEBOOKS.get(problem.code) if version == PROMPT_TEMPLATE_VERSION else None
    if book:
        data.update(symptoms=book["incidents"], acceptance_criteria=[*book["rules"], *book["contracts"]])
    return data


def build_attempt_prompt(problem: ProblemSpec, attempt_number: int) -> PromptBundle:
    if not 1 <= attempt_number <= problem.max_attempts:
        raise ValueError(f"Invalid attempt {attempt_number} for {problem.code}")
    book = CASEBOOKS.get(problem.code)
    if book is None and attempt_number == 1:
        book = {"incidents": problem.symptoms, "rules": problem.acceptance_criteria,
                "contracts": PUBLIC_CONTRACTS.get(problem.code, ())}
    user = _round_text(problem, attempt_number, book)
    if attempt_number > 1:
        user += "\n\n" + RETRY_REVIEW
    return PromptBundle(problem_id=problem.id, template_version=PROMPT_TEMPLATE_VERSION,
                        system_prompt=SYSTEM_PROMPT, user_prompt=user, attempt_number=attempt_number,
                        sha256=_prompt_digest(PROMPT_TEMPLATE_VERSION, SYSTEM_PROMPT, user))


def _prompt_digest(version: str, system: str, user: str) -> str:
    payload = f"{version}\n---SYSTEM---\n{system}\n---USER---\n{user}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def resolve_issued_prompt(
    problem: ProblemSpec,
    attempt_number: int,
    expected_sha256: str,
    *,
    progressive: bool = True,
    snapshot: PromptBundle | None = None,
) -> PromptBundle | None:
    if snapshot is not None:
        if (
            snapshot.problem_id == problem.id
            and snapshot.attempt_number in (None, attempt_number)
            and snapshot.sha256 == expected_sha256
            and _prompt_digest(snapshot.template_version, snapshot.system_prompt, snapshot.user_prompt) == expected_sha256
        ):
            return snapshot
        return None
    if progressive or (expected_sha256 and 1 <= attempt_number <= problem.max_attempts):
        bundle = build_attempt_prompt(problem, attempt_number)
        if not expected_sha256 or bundle.sha256 == expected_sha256:
            return bundle
        prior_text = _round_text(problem, attempt_number, None)
        prior_versions = [(V4_1_TEMPLATE_VERSION, SYSTEM_PROMPT), (V4_0_TEMPLATE_VERSION, V4_0_SYSTEM_PROMPT)]
        if attempt_number > 1:
            # A v5 retry issued before the shared review reminder contained the per-round focus alone.
            prior_versions.insert(0, (PROMPT_TEMPLATE_VERSION, SYSTEM_PROMPT))
        for version, system in prior_versions:
            digest = _prompt_digest(version, system, prior_text)
            if digest == expected_sha256:
                return PromptBundle(problem_id=problem.id, attempt_number=attempt_number, template_version=version,
                                    system_prompt=system, user_prompt=prior_text, sha256=digest)
        if attempt_number <= 3:
            for include_contracts in (True, False):
                legacy_round = _build_legacy_prompt(problem, attempt_number, include_contracts=include_contracts)
                if legacy_round.sha256 == expected_sha256:
                    return legacy_round
    legacy = build_identical_prompt(problem)
    return legacy if not expected_sha256 or legacy.sha256 == expected_sha256 else None


def _build_legacy_prompt(
    problem: ProblemSpec, attempt_number: int | None = None, *, include_contracts: bool = False,
) -> PromptBundle:
    repo_dir = Path(problem.repo_dir)
    rel_files = [p.as_posix() for p in iter_repo_files(repo_dir)]
    tree_lines = "\n".join(f"  - {f}" for f in rel_files[:120])
    if len(rel_files) > 120:
        tree_lines += f"\n  ... (共 {len(rel_files)} 个文件，可使用 list_files / search_text 检索)"

    symptoms_block = "\n".join(f"{i}. {s}" for i, s in enumerate(problem.symptoms, 1))
    criteria_block = "\n".join(f"{i}. {c}" for i, c in enumerate(problem.acceptance_criteria, 1))
    contract = PUBLIC_CONTRACTS.get(problem.code, ()) if attempt_number is not None and include_contracts else ()
    if contract:
        extra = "\n".join(f"- {rule}" for rule in contract)
        criteria_block += "\n\n### 接口与兼容性约定\n" + extra
    constraints_block = (
        "\n".join(f"- {c}" for c in problem.constraints)
        if problem.constraints
        else "- 保持所有既有公共 API 路径、返回结构与历史兼容逻辑不被破坏。"
    )
    hints_line = (
        f"建议优先关注入口：{', '.join(f'`{h}`' for h in problem.entry_files_hint)}\n\n"
        if problem.entry_files_hint
        else ""
    )

    tier_en = TIER_META.get(problem.tier, {}).get("name_en", problem.tier)
    user_prompt = f"""# 后端马拉松 · 修复任务单

- **题目编号**: `{problem.code}` (`{problem.id}`)
- **能力等级**: {problem.tier_zh} ({tier_en.upper()})
- **项目类别**: {problem.category}
- **技术栈**: {problem.tech_stack}
- **题目名称**: {problem.title}

## 一、项目背景与历史债务
{problem.background}

## 二、线上故障现象（待修复缺陷）
{symptoms_block}

## 三、验收标准（隐藏测试将围绕以下全部口径进行严格校验）
{criteria_block}

## 四、工程约束
{constraints_block}

## 五、项目文件清单（共 {len(rel_files)} 个源码文件）
{hints_line}```text
{tree_lines}
```

请深入排查代码中的耦合、缓存、状态流转、并发与边界陷阱，完成彻底且克制的修复。"""

    template_version = LEGACY_TEMPLATE_VERSION
    if attempt_number is not None:
        template_version = CONTRACT_TEMPLATE_VERSION if contract else PREVIOUS_TEMPLATE_VERSION
        heading, rest = user_prompt.split("\n\n", 1)
        if attempt_number == 1:
            stage = "从原题开始，先理解公开验收标准，再修复并自检。"
        else:
            stage = "上轮提交未通过。当前工作区保留了上轮修改，请先核对现有改动，再继续修复。"
        user_prompt = f"{heading}\n\n当前是第 {attempt_number}/3 轮。{stage}\n\n{rest}"
        if attempt_number >= 2:
            focus, check = RETRY_HINTS.get(problem.code, (
                "对照题面，梳理正常操作与历史入口应共同遵守的业务约束。",
                "用同一份业务数据走完提交、重试和查询，核对结果及此前状态。",
            ))
            user_prompt += "\n\n## 本轮排查方向\n" + focus
            if attempt_number >= 3:
                user_prompt += "\n\n## 提交前自检\n" + check

    return PromptBundle(
        problem_id=problem.id,
        template_version=template_version,
        system_prompt=LEGACY_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        sha256=_prompt_digest(template_version, LEGACY_SYSTEM_PROMPT, user_prompt),
        attempt_number=attempt_number,
    )
