# 历史回滚对照单

新版入口沿用既有版本的公共别名。v1 新字段 `archive_ticket`、`previous`、`approval_mark` 和 v2 的 `archive_id`、`from_generation`、`impact_mark` 对应 v3 的 `checkpoint`、`source`、`stamp`。

- `impactReview(tenant,request,sample,checkpoint,source,witness,environment,application)` 建立对照单。`witness` 是抽样单的签封，`source` 是需对照的任意已知历史代；目的代从封存工单读取。两个部署范围都是 1 至 120 个字符。按既有分桶、组别和环境/应用配置规则计算每位原始客户的 `{subject,before:{bucket,release},after:{bucket,release},changed}`；名单使用首次抽样顺序。`changed` 是按 UTF-8 排序的变更 JSON 指针，数组和非对象整体比较，嵌套对象细分。路径转义遵循 JSON Pointer。相同工单及授权参数重投返回该对照单的当前视图，其他参数返回 409 `request_conflict`。缺失记录返回相应 404，签封错误返回 409 `witness_mismatch`。
- `impactView(tenant,request)` 返回 `{review,sample,checkpoint,source,destination,stamp,environment,application,impact,repairs,applied}`。`repairs` 初始为 0，`applied` 初始为 null，获批后保存首次计划。该租户从未成功登记这个评审号，查询返回 404 `unknown_review`。
- `impactRepair(tenant,request,stamp)` 仅从所属的历史来源、目的代及首次抽样名单重新计算投影。实际修复才递增 `repairs`。签封不对返回 409 `impact_stamp_mismatch`，重算签封不一致返回 503 `inconsistent_impact`。
- `impactApply(tenant,request,expect,stamp)` 校验工单签封并保证来源代等于当前代及调用者预期。投影与签封不匹配时返回 503 `inconsistent_impact`，值班端可维修后重试。通过时把目的配置、分桶种子和灰度比例原样恢复到唯一新代。相同工单和签封重放返回首次计划，包括重启且 `expect` 已过期。其他展期或旧版本流程不共用对照单回执。

签封取 `['impact-v1', request, [sample, checkpoint, source, witness, environment, application], destination, impact]` 的 UTF-8 紧凑 JSON；嵌入对象的键排序，不做 Unicode 归一化。校验使用封存工单的 64 位 FNV-1a 字节算法。
