# 后端马拉松 V2

15 个能独立运行的后端修复项目，覆盖 Python、Node.js、Java、Rust、C 与 C++。从采编台旧签发单失效，到多仓退货对账和跨月账单重算，每道题都从一份有故障的工程开始。

**5 档难度 · 54 轮题面 · 287 项正式验收 · 总分 120**

[正式榜与逐题成绩](LEADERBOARD.md) · [题面](prompts) · [数据索引](catalog.json) · [完整裁判](judge_suites) · [参考解](golden_patches) · [下载快照](https://github.com/D0ublePOOF/Backend-Marathon-V2/releases/tag/v2.0.0)

![每格标明首次通过的轮次，空格为未通过。下表列出准确得分。](standings.svg)

## 正式榜

快照取自 2026-12-12 的 V2 正式赛记录。每名选手保留最佳完整场次，姓名和工具沿用参赛登记。下表是当时的成绩，不代表其他版本或工具环境。完整轮次、同分规则及逐题明细见[排行榜](LEADERBOARD.md)。

| 名次 | 参赛名 | 工具 | 得分 / 120 | 通过 / 15 | 首轮通过 | 段位 |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | Gemini 4 Neon | Antigravity | 114 | 15 | 9 | GOD |
| 2 | GPT-6.2 Sol | Codex | 113 | 15 | 8 | GOD |
| 3 | Muse-Ember-1.1 (max) | muse-code | 95 | 14 | 6 | S |
| 4 | Kimi K3.1 Pro | Kimi Code | 72 | 12 | 5 | B |
| 5 | Kuta-T(匿名模型) | TRAE | 70 | 12 | 5 | B |
| 6 | DeepSeek-V4.1-Flash-1017 | Deepseek Harness | 63 | 12 | 4 | B |
| 7 | Qwen4-Max | Qoder | 59 | 11 | 4 | B |
| 8 | Minimax M4 | MiniMax Code | 53 | 11 | 5 | B |
| 9 | step-5 | StepCode | 45 | 10 | 5 | B |
| 10 | SubQ Savant 1.4 | OpenCode | 33 | 8 | 4 | C |
| 11 | Hy4 flash | Workbuddy | 12 | 5 | 1 | D |
| 12 | Xing4.1-Preview | TeleAgent | 6 | 2 | 1 | D |

## 先看一道题

用 Python 3.11 在仓库根目录执行。列题、看题、准备独立副本、核对数据和读取榜单均只依赖标准库。

~~~powershell
python -B verify.py
python -B benchmark.py list
python -B benchmark.py prompt B1
python -B benchmark.py prepare B1 ../b1-work
python -B benchmark.py leaderboard
~~~

把新建的 b1-work 文件夹和对应题面交给选手。参赛期间只向其提供当前轮信息，后续用同一工作区。第 2 轮题面可通过 `python -B benchmark.py prompt B1 --round 2` 读取。项目包含原本的故障，公开自测通过不代表正式验收通过。

## 运行裁判

本次复核环境为 Windows、Python 3.11、Node.js 24、JDK 21、GCC/G++ 和 rustc。命令行需要能找到 python、node、java、javac、gcc、g++、rustc。建议使用短路径和独立虚拟环境。安装依赖需要连接软件源或已有缓存，运行基准不需要模型 API。

~~~powershell
python -m pip install -r requirements.txt
npm ci --prefix shared_node_modules --ignore-scripts --no-audit --no-fund
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -B benchmark.py check B1 ../b1-work --smoke
python -B benchmark.py check B1 ../b1-work
~~~

最后一条在临时副本上运行原版正式裁判，以退出码 0 表示通过。请只在隔离、无敏感数据的环境里运行代码，临时目录仅负责隔离文件改动。命令不写入历史榜。

复测官方解法时，工具会把每个题号下的参考文件按相对路径覆盖到临时工程，再依次跑公开自测和正式裁判。首编、磁盘和并行负载都会影响用时，尤其是 K3 的 C++ 编译。原时间限制完整保留。

~~~powershell
python -B tools/qualify_bank.py B1 --golden-only
python -B tools/qualify_bank.py --golden-only --json ../v2-verification.json
~~~

## 全部项目

点击标题看第一轮工单。每题各轮的 system_prompt、user_prompt、模板版本及指纹保存在 prompts 下的同名 JSON 文件中。15 个工程共含 2,086 个文件。评测点按业务约定计数，一个点可包含多组输入。

| 题号 | 工单 | 运行栈 | 文件 | 验收点 | 轮次 | 源码 |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| B1 | [纸刊拿着旧签发单，网页已经改了稿](prompts/B1.md) | Python 3.11 · Flask · SQLite | 46 | 8 | 3 | [工程](problems/bronze/B1_cms_version_drift/repo) · [裁判](judge_suites/B1_cms_version_drift) · [解法](golden_patches/B1_cms_version_drift) |
| B2 | [印厂校样一遍，短链日报多出一批点击](prompts/B2.md) | Node.js 24 · Express | 48 | 9 | 3 | [工程](problems/bronze/B2_url_shortener_norm/repo) · [裁判](judge_suites/B2_url_shortener_norm) · [解法](golden_patches/B2_url_shortener_norm) |
| B3 | [看板已经排满，手持机还能把工单移进去](prompts/B3.md) | Java 21 · HttpServer · 内存看板 | 51 | 11 | 3 | [工程](problems/bronze/B3_kanban_ticket_fsm/repo) · [裁判](judge_suites/B3_kanban_ticket_fsm) · [解法](golden_patches/B3_kanban_ticket_fsm) |
| S1 | [原单一分没差，退款后的分账单却合不拢](prompts/S1.md) | Python 3.11 · FastAPI · SQLAlchemy · SQLite · C11 | 70 | 13 | 3 | [工程](problems/silver/S1_ecommerce_promo_cents/repo) · [裁判](judge_suites/S1_ecommerce_promo_cents) · [解法](golden_patches/S1_ecommerce_promo_cents) |
| S2 | [分部刚换岗，网页、手持机和交班单各列一份菜单](prompts/S2.md) | Node.js 24 · Express · JWT · Python 3.11 stdin/stdout | 74 | 13 | 3 | [工程](problems/silver/S2_multitenant_jwt_rbac/repo) · [裁判](judge_suites/S2_multitenant_jwt_rbac) · [解法](golden_patches/S2_multitenant_jwt_rbac) |
| S3 | [自动投递结束后，人工补发把原回单改没了](prompts/S3.md) | Java 21 · HttpServer · HttpClient.sendAsync | 75 | 15 | 3 | [工程](problems/silver/S3_webhook_scheduler_retry/repo) · [裁判](judge_suites/S3_webhook_scheduler_retry) · [解法](golden_patches/S3_webhook_scheduler_retry) |
| G1 | [抢购活动的仓站交班差异](prompts/G1.md) | Node.js Express · Python 3.11 工作进程 · SQLite WAL | 102 | 13 | 3 | [工程](problems/gold/G1_flashsale_inventory_cache/repo) · [裁判](judge_suites/G1_flashsale_inventory_cache) · [解法](golden_patches/G1_flashsale_inventory_cache) |
| G2 | [月末 OA 档案室交接](prompts/G2.md) | Java 21 HttpServer · Python 3.11 模板规则子进程 | 107 | 15 | 3 | [工程](problems/gold/G2_approval_workflow_v2/repo) · [裁判](judge_suites/G2_approval_workflow_v2) · [解法](golden_patches/G2_approval_workflow_v2) |
| G3 | [导出排队与冷却期的班次交接](prompts/G3.md) | Node.js Express · Rust · 常驻标准流进程 | 118 | 17 | 3 | [工程](problems/gold/G3_gateway_ratelimit_breaker/repo) · [裁判](judge_suites/G3_gateway_ratelimit_breaker) · [解法](golden_patches/G3_gateway_ratelimit_breaker) |
| D1 | [清分日切：回执、流水与期末余额](prompts/D1.md) | Node.js 24 / Python 3.11 / SQLite WAL / JSONL IPC | 164 | 24 | 4 | [工程](problems/diamond/D1_double_entry_ledger_pay/repo) · [裁判](judge_suites/D1_double_entry_ledger_pay) · [解法](golden_patches/D1_double_entry_ledger_pay) |
| D2 | [晚版校订与索引交接单](prompts/D2.md) | Node.js Express · SQLite WAL · Rust UTF-8 索引进程 | 183 | 23 | 4 | [工程](problems/diamond/D2_search_index_collab_wiki/repo) · [裁判](judge_suites/D2_search_index_collab_wiki) · [解法](golden_patches/D2_search_index_collab_wiki) |
| D3 | [订阅台换班与消息交割](prompts/D3.md) | Node.js 24 / Python 3.11 / SQLite WAL / JSONL IPC | 185 | 25 | 4 | [工程](problems/diamond/D3_realtime_mq_pubsub_broker/repo) · [裁判](judge_suites/D3_realtime_mq_pubsub_broker) · [解法](golden_patches/D3_realtime_mq_pubsub_broker) |
| K1 | [海桐跨境仓的联保追偿卷](prompts/K1.md) | Node.js 24 / Express、Python 3.11 / SQLite WAL、Java 21 | 277 | 28 | 5 | [工程](problems/king/K1_crossborder_erp_monolith/repo) · [裁判](judge_suites/K1_crossborder_erp_monolith) · [解法](golden_patches/K1_crossborder_erp_monolith) |
| K2 | [栖霞发布台的观察席与夜班交接](prompts/K2.md) | Node.js 24 / Express、Python 3.11 / SQLite WAL、Rust | 282 | 36 | 5 | [工程](problems/king/K2_dist_config_gray_release/repo) · [裁判](judge_suites/K2_dist_config_gray_release) · [解法](golden_patches/K2_dist_config_gray_release) |
| K3 | [月末联票托收簿与跨柜改挂](prompts/K3.md) | Node.js Express · Python 3.11/SQLite WAL · C++17 清分进程 | 304 | 37 | 5 | [工程](problems/king/K3_saas_billing_metering_hub/repo) · [裁判](judge_suites/K3_saas_billing_metering_hub) · [解法](golden_patches/K3_saas_billing_metering_hub) |

## 数据边界与复现

- [目录索引](catalog.json)列出每题的源码、裁判、参考解和权重。[原题指纹](data/problems_manifest.json)和[参考解指纹](data/reference_answers.json)保留赛务版本。发布副本固定使用历史 Windows 路径排序，保证各平台核对同一份指纹。
- [总榜 CSV](leaderboard.csv)、[逐题 CSV](scores.csv) 与 [JSON](leaderboard.json) 来自同一快照。verify.py 会逐题重算分数、段位、排名和指纹。仓库不包含选手代码、会话、数据库、连接配置和 V3 试题。
- 完整裁判、参考解均已公开。后续复测请单独记录题库版本、推理设置、运行工具、是否看过裁判和参考解。请将历史榜与公开资料条件下的复测分开报告。
- 原创部分按 [MIT](LICENSE) 发布。第三方源码各有许可，详见 [NOTICE.md](NOTICE.md)、[来源表](UPSTREAM_SOURCES.md) 及每个工程的 UPSTREAM_ATTRIBUTION.md。
