# 夜间导出

夜班使用 /legacy/export，清晨接班改走 /proxy/export。夜间对账单按客户号原样归集。计费报文保留 x-ratelimit-remaining。本地额度不够时返回 HTTP 429。正文的 error 是 RATE_LIMITED，retryAfterMs 是需等待的毫秒数。响应头 Retry-After 把等待时间向上取整到秒。
