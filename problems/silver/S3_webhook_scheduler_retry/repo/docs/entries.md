# 入件

/outbox/notice 接受 tenant、ref、topic、at；旧版 /v1/envelope 接受 account、serial、kind、when。时间字符串带 ISO 8601 偏移量；运行班表的 /outbox/tick 接收 UTC 的 at。GET /outbox/job?id=1 导出回执与投递记录。

以下两张单有相同的租户、原件号和预约时刻，事件分别为 opened 和 closed，应分别取得回单。

用 POST /outbox/notice 交网页入件单。

```properties
tenant=city
ref=edition-9
topic=opened
at=2025-07-01T09:00:00+08:00
```

用 POST /v1/envelope 交旧柜台入件单。

```properties
account=city
serial=edition-9
kind=closed
when=2025-07-01T01:00:00Z
```
