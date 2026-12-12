# 销售单

open 以 tenant、stock 建立新账套，stock 为仓号到非负件数的对象。sale 接收 tenant、order、正整数 units、整数分 unit_minor、十进制 rate 与可选 lane。默认线路 standard。优先仓顺序由公开线路表定义，未列仓按仓号升序。成功返回 order、amount 与按实际仓号列出的 dispatch；库存不足返回 409 insufficient_inventory。发货、总账和库存移动必须一起提交。一张单的金额按整单源币分乘汇率再按 HALF_EVEN 取整。

同租户内销售键为 order，退货键为 return_ref，不分网关或客户端版本。含前导零的号码与长数字串保留全部字符。同键同业务输入重发返回首次凭证，同键不同正文返回 409 document_conflict。十进制尾零、字段别名与 JSON 字段次序不影响业务等价性。

## 仓库与财务交接

snapshot 返回 revision、各仓 stock、销售减退款的 net 分与 posting_count。open 建立的初始版本为 0；每张首次成功的销售或退货令版本加一。跨柜台读需能看见在其调用之前已完成的提交。invoice 可读取指定 order 的 units、returned、amount、rate 和 lane。

report 输入 tenant 和 report，返回定义中的 columns、title 及按查询指定次序输出的 rows。movement 用于库管对账，journal 用于财务对账。不同账套各自独立，所有提交在重新启动后可查询。
