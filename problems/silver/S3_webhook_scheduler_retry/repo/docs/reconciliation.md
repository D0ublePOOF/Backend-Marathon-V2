# 核对单

回调中 id 对应分发记录，ref 是商户原件号，attempt 为从 1 起的发送序号。每次 tick 等到本轮已领取的回执写完后返回 dispatched 计数，回执中的 at 为该轮 UTC 秒数。

`GET /outbox/report?tenant=west&day=2025-02-01` 返回 `tenant`、`day`、`attempts` 和 `statuses`。状态键为 HTTP 数字码字符串。日报统计已写回的回调，查询没有回调的日期时统计归零。
