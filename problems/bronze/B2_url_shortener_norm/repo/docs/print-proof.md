# 校样单

新版印厂向 `POST /api/print/proof` 发送 `{"codes":["May","city"],"as_of":1735689600000}`。省略 `as_of` 时取服务时钟；传入时必须是安全整数毫秒。旧机向 `POST /v1/proof-sheet` 发送 `{"cards":"May,city","millis":"1735689600000"}`。旧机的时间是可选的十进制整数字符串。

按第一次出现的顺序逐张校样。已登记短码保留建卡时的拼写，缺卡保留第一处的拼写并去掉两端空白。校样不产生读者流量。新版每行返回 `code/state/target`，放进 `rows`。旧机相应字段为 `short/result/destination`，放进 `cards`。可投放为 `ready`，到期为 `expired`，没有登记为 `missing`。后两种的目标是 JSON null。两端的 `totals` 都含三个状态的张数，包括零。

名单至少一项，只接收字符串短码。任意短码格式不合法、缺少名单或时刻不合法，整单返回 400。
