# 结算分账预览

网页向 `POST /api/orders/{order_id}/tender-preview` 提交 `{"channels":[{"name":"Till-A","weight":2},{"name":"Till-B","weight":1}]}`，读取 `order_id`、`outstanding_cents` 和 `shares`。每行有 `channel` 和 `cents`。旧机向 `POST /counter/v1/tenders/{order_id}` 提交 `{"purses":[{"register":"Till-A","parts":"2"},{"register":"Till-B","parts":"1"}]}`，读取 `sale`、`due` 和 `purses`。每行有 `register` 和 `net`。

渠道名去首尾空格，保留原拼写。长度 1–32，可用 ASCII 字母、数字、下划线和短横线。同一单内忽略大小写后必须唯一。权重为 0 到 9223372036854775807，网页收 JSON 整数，旧机收十进制数字字符串；至少一个权重大于零。非法单返回 400，缺少订单返回 404。

每次按该订单的实付减累计退款结余分配。按权重比例取整分，按余数从大到小、同余按输入顺序派剩下的分。返回所有渠道，含分到零的渠道。零余额也照常校验输入。预览只读，同一订单可用不同渠道反复试算。
