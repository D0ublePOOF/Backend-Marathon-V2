# 柜台账期日历

`POST /calendar/:version/:operation` 支持 v1、v2、v3。字段别名为 `imports/calendar-aliases.json`，名称冲突和格式非法返回 422。所有操作需要租户 `tenant` 和文本日历标识 `schedule`（空或超过 512 UTF-8 字节无效）。以下使用 v3 字段。

`save` 需要账期起点 `start`（`YYYY-MM`，从 1970 年起）、`count`（1–72）、当地账期关门的日 `day`（1–31）、小时 `hour`（0–23）、当地相对 UTC 的 `offset`（-720 到 840 整分）及 `expect`（非负 64 位十进制版本字符串）。每个候选账期缺少指定日时采用当月最后一天；账期显示月份使用当地月份，截止时刻换算为 UTC 绝对秒。只允许截止时刻在 1970–9999 年范围内。

初次保存时 `expect` 为 `0`。保存时同名日历的最后版本须与 `expect` 相符，否则 409 `calendar_stale`，不产生版本。成功返回 201 与 `schedule`, `revision`, `months`。`months` 中每项有 `period` 与 `due`（UTC 整秒），按绝对秒升序，同秒按账期升序。时间远期超过 32 位绝对秒的日历应继续可用。

`show` 返回最后保存的日历。可另传十进制字符串 `target` 查任一保留版本，陌生版本或别的租户资料为 404 `schedule`。历史读回应与保存回执相同。
