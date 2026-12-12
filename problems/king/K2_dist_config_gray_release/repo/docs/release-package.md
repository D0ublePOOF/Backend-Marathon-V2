# 发布包入账

使用 `POST /v1/publish-package`、`POST /v2/publish-package` 或 `POST /v3/publish-package`，以 UTF-8 JSON 对象上传。现有 `publish` 路径供旧客户端直接使用。发布包校验通过后，按同一发布计划和工单规则入账。

| 字段 | v1 | v2 | v3 |
|---|---|---|---|
| 项目 | `namespace` | `project` | `tenant` |
| 工单 | `ticket` | `change_id` | `request` |
| 观察到的代际 | `base` | `if_generation` | `expect` |
| 配置 | `segments` | `document` | `config` |
| 流量比例 | `percent_bp` | `basis_points` | `weight` |
| 分桶种子 | `campaign` | `cohort_seed` | `salt` |
| 可选版本标签 | `label` | `label` | `label` |

入口接受同一版本的历史名或标准名。同一语义字段出现两次、存在未知字段、缺必填值、字段类型错误或超出下列范围时返回 HTTP 422 `invalid_package`，且不占用工单和版本。项目与工单为 1–240 个 Unicode 字符的文本，分桶种子与标签为 0–240 字符。观察代际为 0–9007199254740991 的整数，比例为 0–10000 的整数。

`config` 可包含 `global`、`environments`、`applications`。每一项必须为对象，环境及应用目标的值也必须为对象。目标的配置值与普通 `publish` 一致，可有数组、标量、对象及空值。已校验的包沿用同一发布确认、活动候选与失败错误码。重试或跨入口提交也沿用普通工单契约。未知接口版本返回 HTTP 404 `version`。
