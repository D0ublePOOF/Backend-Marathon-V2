# 值班手册

open 以 tenant、新客户 profile（默认为 standard）、可选 defaults 建档，初始版本与代际均为 0，稳定版 0、无候选、weight 0、salt 为 bootstrap。publish 提交完整 config、weight、salt 和可选 label。项目有候选时禁止新发布，返回 409 rollout_in_progress。应用一个从 1 开始的全新版本号，老版本的内容永不变化。

rollout 以 release 选择当前候选，可增减比例。weight 取 0..10000 的整数；10000 将候选升为稳定版、清空候选，保留本次 salt 和 10000。rollback 的 target 是一个已存在且较当前代际小的历史代际，恢复其完整读视图（包括 salt 和 weight），新写入一代历史。编号继续递增，后续发布总在所有历史版本号之后分配。

三个变更操作均需 request 与 expect。第一次成功变更需 expect 等于当前代际，否则返回 409 stale_generation。每次成功变更使代际加一。同租户同工单同操作和相同业务字段的任意重放返回首次回执，即使代际已推进。签名不计入请求号、项目名、expect 或 JSON 键序。相同工单号对应不同操作或正文时返回 409 request_conflict。失败命令不留变更、回执或版本。
