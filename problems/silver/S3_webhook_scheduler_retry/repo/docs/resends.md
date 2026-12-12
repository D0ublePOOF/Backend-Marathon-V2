# 值班台补发单

原通知达到 `dead` 后，向 `POST /outbox/replay` 提交表单 `id/ticket/at`。旧柜台向 `POST /v1/resend` 提交 `receipt/slip/when`。票号去两端空格、区分大小写，不能为空。预约带时区，按 UTC 整秒比较。找不到原回单返回 404 `missing`。每一张失败回单只准派一张后继单。

首次受理返回 201 和新回单。它沿用租户、原件号、事件种类，新分配 ID，按本次预约从 waiting 开始，历史为空，最多再投三次。原回单和原通知入口的索引不变。相同租户、票号、来源 ID 和预约时刻的重送返回 200 和子单当前内容，已经签收也不再投递。相同租户和票号改来源或预约，返回 409 `ticket`。票号首次登记时，回单还没有失败返回 409 `state`，已有后继返回 409 `successor`。失败请求不占票号，不创建工作项。不同租户独立使用票号。并发按同样规则结算。

`GET /outbox/lineage?id=回单ID` 接受链上任一 ID，返回 `root`、从首单到末单的 `jobs` ID 数组、全链累计投递数 `attempts`、末单状态 `latest_state`。缺单返回 404 `missing`。日报按各次实际投递的 UTC 日期分别统计原单与子单。同一天跨原件的流水也要归入所属租户。

`GET /v1/trace?receipt=回单ID` 用旧柜台字段 `first/receipts/sent/state` 打印同一条补发链。
