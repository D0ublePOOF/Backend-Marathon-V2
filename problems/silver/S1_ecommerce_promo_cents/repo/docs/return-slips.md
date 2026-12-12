# 退货凭条和旧机重印

网页 POST /api/orders/{order_id}/refund-slip。JSON 例为 {"ticket":"R-03","items":[{"sku":"A","quantity":2},{"sku":"B","quantity":1}]}。同一 SKU 可以扫多行，正整数件数合并，凭条按第一次扫描的顺序打印。ticket 去首尾空白，限 1–40 个 ASCII 字母、数字、下划线、短横线，区分大小写；每张原订单独立编号。单子不能为空，每行必须有商品和正整数件数。格式错误为 400 invalid_slip，缺订单为 404 no_order。

成功写入返回 201 和 order_id、ticket、lines、refund_cents、total_refunded_cents。每行是 sku、quantity、cents。凭条与单件退款共用该订单每行的累计已退件数、累计已退分。按原小票分得的实付计算，累计应退向下取整，本次只付差额。退件超过剩余数量或原单没有这项商品，退回整单，400 unavailable_line。任何一行没收下，所有商品和票号都留给更正后的单子。

同票号、同商品和合计数量重送，返回 200 和第一次签发的完整凭条，扫描顺序和分几次扫无关。若同票号更改商品或合计数量，返回 409 ticket_conflict。之后又有退货，旧凭条仍按签发当时的行序、退款和累计额重印。旧机 GET /counter/v1/refund-slip/{order_id}/{ticket} 取 sale、slip、credit、to_date、rows，行字段用 stock、units、net；缺凭条为 404 no_slip。网页退款、日结、分账预览都要看到已经签发的金额。
