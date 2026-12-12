# 关账单

tools/report.py 接收数据库和 reports 中的报表名，在只读连接生成 JSON。票据、冲销、额度包和版本按照租户分别对账。

财务关账调用 `python tools/report.py <数据库> <报表名>`，输出 JSON 行数组。催收相关的金额字段统一用十进制整分字符串，撤销标记用 0 或 1。

| 报表 | 每行字段和顺序 |
|---|---|
| collection_cashbook | tenant、plan、payment、minor、reversed。按租户、首次收款顺序列出全部回款，撤款保留原行。 |
| collection_due | tenant、plan、invoice、period、date、due、minor。直接使用签发时的各期原文，当地日期、UTC 整秒和金额都不随日历改版而变化。按租户、到期秒、计划号、期次排序。 |
| collection_coverage | tenant、period、invoice、voided、plan、principal。每张原始发票一行，含已撤票；没有计划的 plan 为 null。按租户、账期、发票号排序。 |
| collection_void_exposure | tenant、invoice、plan、unresolved、payments。只列已撤销发票且计划仍有未撤款的回款，报告未撤款的整分之和与笔数。按租户、计划号排序。 |

老档案只有发票而未安装催收表时，覆盖清单按原发票列出未登记的计划。其余三张催收表返回空数组。打印报表用只读连接，不修改老档案。
