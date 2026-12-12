# 海桐多仓订单台

柜台与财务读端共享同一商户账套。对外接口为 POST /v1、/v2 或 /v3 加操作名，正文为 UTF-8 JSON。仓库标识、订单号及退货凭证号是外部分配的文本。

在裁判提供的运行环境执行 python -B tests/smoke_service.py。开发时也可以运行 python -m ops.replay samples/pacific-feed.json。回放工具创建临时目录、编译结算引擎并在系统分配的本机端口上运行两个柜台。

接口与结账口径见 docs，承运线路与历史报表在 catalog 中登记。

月末三本账的操作和凭证格式分别见 [批次成本](docs/lot_valuation.md)、[银行核销](docs/bank_matching.md) 和 [混装货溯源](docs/origin_trace.md)。原销售、退货、口岸结单和费用票据继续使用原来的接口。

追偿柜收齐仓库、银行和采购三本账后，办理报价、封卷、过账、签收与口岸附页。字段、老版本表头和交班库口径见[召回追偿柜台办单手册](docs/recall_claims.md)。

本次事故涉及几家货主和同一个互助基金。合办时可以查[联保约款](docs/pool_policy.md)、[互助金收支章程](docs/fund_charter.md)、[联办签卷规程](docs/pool_filing.md)及[口岸附页约定](docs/clearance.md)。
