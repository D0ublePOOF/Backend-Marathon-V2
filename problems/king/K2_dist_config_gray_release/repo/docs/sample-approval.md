# 抽样签发门禁

五个操作仍使用 `POST /{v1|v2|v3}/{action}`，以及既有版本的公共字段别名。`sample` 是抽样工单号，v1/v2 分别可用 `sample_ticket` / `sample_id`。`roster` 是客户标识数组，v1/v2 分别可用 `visitors` / `clients`。

- `sampleStage(tenant,request,target,weight,roster)` 为指定历史代的有效候选试算晋量，`weight` 不小于该代已发布的权重，最大为 10000。历史代未知返回 404 `unknown_generation`，无候选或降低权重返回 409 `ineligible_sample`。名单为 2 至 48 个不同原始字符串，每项不超过 192 UTF-8 字节；大小写、组合重音和空格有意义。无效名单或权重返回 422 `invalid_sample_spec`，孤立代理码元返回 400 `invalid_request`。同工单、同代、同权重、同成员集合重放返回首次 `{ticket,target,weight,witness}`；成员次序不影响匹配，其他内容变化返回 409 `request_conflict`。
- `sampleView(tenant,sample)` 返回 `{ticket,target,weight,witness,entries,approval,rebuilds}`。`entries` 按客户的 UTF-8 字节排序，每项 `{subject,bucket,candidate}`；候选严格要求 `bucket < weight`，且 `bucket` 使用该代种子。`approval` 是已发布审批回执或 null。`rebuilds` 初始为 0。
- `sampleApprove(tenant,request,sample,expect,witness)` 在同一事务中校验签封、采样代及当前代 `expect`，按抽样权重发布现有候选，使用计划现有晋升规则，返回 `{ticket,plan,witness}`。签封错误、计划已过时代、抽样工单已被另一请求批准，分别返回 409 `witness_mismatch`、`stale_generation`、`sample_used`。同审批工单、同样本和签封重投返回首次结果，即使 `expect` 已旧。同审批工单修改样本或签封返回 409 `request_conflict`。审批票与其他类型工单独立。
- `sampleRebuild(tenant,sample,witness)` 使用采样时冻结的目标与名单重新计算投影，签封错误返回 409 `witness_mismatch`。只在存在实际投影差异时写入，`rebuilds` 递增一次。重新计算的签封与原票不一致时返回 503 `inconsistent_sample`。重建返回与 `sampleView` 相同的数据。
- `sampleReport(tenant,after?,count?)` 按工单字节顺序分页，`after` 排除本票及之前，`count` 默认为 12、范围 1 至 24。每项返回 `{ticket,target,next_weight,witness,approved_request,rebuilds}`，外层含 `rows,next`，无后续页时 `next` 为 null。引用未知工单返回 404 `unknown_sample`。

## 签封规约

使用 64 位 FNV-1a，初值 `0xcbf29ce484222325`，每输入一字节异或后乘 `0x100000001b3` 取低 64 位。每个字段以前缀 U32 大端字节长度封装。字段依次是 ASCII `roster-v1`、目标代际 U64 大端、目标种子 UTF-8、规划权重 U32 大端、名单数量 U32 大端，随后按签封顺序追加每个客户的 UTF-8 原文、桶号 U32 大端、候选标志单字节（0/1）。返回 16 位小写十六进制字符串。签封用于检测线下抽样数据的一致性。
