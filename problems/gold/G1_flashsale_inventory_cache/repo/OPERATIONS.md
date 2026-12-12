# 库存站点交班手册

在 repo 根目录运行 `node gateway/server.js ./stock.sqlite`。启动行是分配到的本地端口，关闭标准输入会退出。多个站点可指向同一路径。Python 工人使用 PATH 上的 python，可用 STOCK_PYTHON 指定解释器。Node 按 NODE_PATH 加载 Express。

创建 SKU 使用 POST /api/inventory，字段为 sku、total_stock。POST /api/reservations 接收 sku、user_id、qty、ttl_seconds 和可选 receipt、now，返回 reservation_id。无 receipt 表示每次创建独立单。所有时刻以 Unix 整秒传输；截止时刻只由 POST /api/reservations/expire 主动结算。POST /api/reservations/{id}/confirm 或 /cancel 用于结单。

扫码台 POST /counter/v1/picks 使用 item、customer、reference、cases、pack、holdSeconds、at；each、pair、inner、carton、pallet 分别为 1、2、6、12、48 件。其回执 units 为件数，lane 为交班代码。GET /counter/v1/stock/{sku} 返回 free、onHold、sent。GET /api/inventory/{sku} 返回 available、reserved、sold 和 total_stock。

GET /reports/balance/{sku} 是财务库存快照，/reports/closeout/{sku} 按状态汇总 receipts 和 units；另有按单号、拣货时段、已发件数、过期、作废及周转统计查询。报表每次读取最新已提交业务。

### 暂存交班

仓站交班支持先暂存再结算。`GET /api/handovers/{sku}/staged/{sheet}` 返回持久状态和
`ETag`，用于两个网关的扫码台刷新。`/timeline` 按过账序记录谁暂存、谁关闭以及分类。
`POST /api/handovers/{sku}/staged/recover` 是夜班恢复口，按暂存顺序处理有限单数。
`ready` 表示排队，`applied` 表示已按录入版本结算，`expired` 表示接班时刻超限，
`blocked` 表示库存版本或预留票据需要人工复核。状态中的 `confirmation` 在成功时为结算回执，
在 blocked 时为失败事由，其余情况为空。

财务端可由 `/reports/staged-by-desk/{sku}`、`staged-conflicts`、`staged-occupancy`、
`staged-audit-gaps`、`staged-pickup`、`staged-transfer-audit`、`staged-unreleased` 与
`staged-snapshot-balance` 拉取分桌工作量、冲突、未结算票据及历史余额。

即时交班可以提交已经暂存的同内容单据。两种操作共用同一库存凭据与结果。

### 过账审计

`GET /api/ledgers/{sku}?after=0&limit=25&kind=handover` 查询过账流水。`kind` 可省略，
`after` 为上一页的 `cursor`。扫码终端 `GET /counter/v1/activity/{sku}?since=0&rows=20`
返回同一账本中的结单记录。存量库存启用过账审计后会记录新写入，历史事件不会倒填。
财务报表读取 ledger-balance-continuity、ledger-units-conservation、ledger-settlement-totals、
ledger-booking-gaps、ledger-cumulative-movement、ledger-posting-kind、ledger-review-docket 和
ledger-timed-exposure。`STOCK_POSTING_WORKERS` 指定单站 1 至 8 个工人，默认 3。

### 仓站交班流水封卷

向 `/api/ledgers/{sku}/cuts/{cut}` 提交 POST 可封存这一刻已提交的流水。可选的 `kind` 取值与流水查询相同。首次返回 201，重放返回 200，均给出 `sku,cut,kind,through`。不指定分类时 kind 为 null。through 是该 SKU 全部分类中最后一条流水序号。换分类重用卷号返回 409。未知 SKU、卷号返回 404，非法分类或页参数返回 422。不同 SKU 可重用卷号。

GET 同一路径按 after（默认 0，非负安全整数）和 limit（默认 25，1 至 100）翻页，仅接受规范十进制整数文本。响应在封卷回执上增加 rows、cursor、more。rows 保留流水完整字段，按 sequence 升序，满足 after < sequence <= through。仅有下一条同分类记录才有 more，空页 cursor 回传 after。封卷可在其他仓门与重启后读取。每页的 ETag 按实际 UTF-8 JSON 字节生成。If-None-Match 支持弱标签、标签列表与星号，命中返回空的 304。Cache-Control: no-cache 强制取回 200 的完整正文。
