# 发布交班封存

`checkpoint` 接收 `tenant`、`request`、`target`，封存该项目已存在的代。返回 `target` 和 `witness`。同项目同工单与同历史代返回同一封存。用同工单封存另一代返回 409 `checkpoint_conflict`。目标代不存在返回 404 `unknown_generation`。

`reconcile` 接收 `tenant`、`request`、`expect`、`witness`。未知封存返回 404 `unknown_checkpoint`，校验值不同返回 409 `checkpoint_conflict`。首次回放要求当前代等于 `expect`，否则返回 409 `stale_generation`。回放按新代记账，恢复原稳定版、候选版、比例和种子。恢复原子记录回执。相同回放可重复提交，结果保持首次确认。普通发布工单与封存工单各有独立命名空间。

历史台 `report` 的 `checkpoints` 报表按工单原文排序，未回放时 `applied_generation` 为空。三代柜台用户直接保留工单原文，v1 `seal` 和 v2 `checkpoint_seal` 对应 `witness`。

封存校验值使用 64 位 FNV-1a，输入为 UTF-8 紧凑 JSON 数组 `[tenant,generation,stable,candidate,weight,salt]`，保留实际 Unicode 字符。起始值 `0xcbf29ce484222325`，每字节异或后乘以 `0x100000001b3`，保留低 64 位。返回 16 位小写十六进制。交班单校验值用于核对存档。
