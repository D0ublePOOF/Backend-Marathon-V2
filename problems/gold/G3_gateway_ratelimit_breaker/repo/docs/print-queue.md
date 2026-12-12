# 批量交付

现行入口为 `POST /gateway/batches`，接收 `{"items":[{"service":"export","quantity":2}]}`。
印刷终端走 `POST /legacy/print-batch`，发送 `{"entries":[{"route":"/legacy/export","copies":2}]}`。
旧终端也可填写目录中的服务名。每批最多 24 行及 24 份。份数必须为正整数。非法内容返回 400。
两种格式使用各自现有客户标识和费率。检查整个批次工作量后统一准入，拒收不送后端且不计费。
批次准入占一个探测名额。每份在同一截止时间内发送，收据按请求行及份数排序，现行返回 `207` 和 `items`（`service`、`statuses`），旧终端返回 `207` 和 `entries`（`route` 为目录服务名，`codes` 为逐份状态）。
批内的有效 5xx 和转换后的 502 令整批计一次故障，其他状态视为成功。
老进程缺少批量命令时，批量请求返回 503 并保持余额，原有单件协议仍可使用。

合作柜台名单由 `createApp({ contractedCustomers })` 注入，客户号区分大小写。目录费率按 UTC 生效窗口和允许的来源台应用于批次和单次请求。`GET /gateway/rates` 和 `GET /legacy/rate-book` 返回该客户当前费率，不占额度。
费率目录加 `?layout=edition` 可领取按办公室分组的班次面板，含 UTC `businessDay`、`desk`、`offices` 和摘要。摘要基于这三个字段按此顺序组成的紧凑 UTF-8 JSON，使用小写 SHA-256。
