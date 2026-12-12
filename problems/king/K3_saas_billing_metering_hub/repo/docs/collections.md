# 催收分期和回款

柜台向 `POST /collections/:version/:op` 交 JSON，支持 v1、v2、v3。先试算或登记计划，再登记回款。例如，下面的报文把五月的已开发票分成三期，按历史日历 1 的营业日催收。

```json
{"tenant":"A","invoice":"May","schedule":"store","revision":"1","plan":"0009","start":"2025-05","weights":["1","2","4"],"convention":"modified_following","lag":0,"holidays":["2025-06-02"]}
```

preview 需要除 plan 以外的上述字段，lag 默认 0，holidays 默认空数组。issue 另需 plan。show 和 statement 只用 tenant、plan。post 另需 payment、minor，reverse 只需再加 payment。invoice、schedule、plan、payment 都是保留原文的非全空白字符串，不超过 160 个 UTF-8 字节。v1 别名依次为 account（tenant）、bill、book、edition、sheet、first、parts、roll、closed、remittance、tender；v2 别名为 namespace、document、calendar、version、batch、cycle、shares、adjustment、closures、voucher、paid。lag 在所有版本同名。同一报文同时提供别名和原名返回 422 collection_packet。

取本租户指定发票的原始金额和指定日历的确切历史修订。revision 是正整数字符串，无前导零，最高 9223372036854775807。start 用 YYYY-MM，不能早于原发票账期；历史日历必须从该月起连续覆盖全部分期。未知发票返回 404 collection_invoice，发票已撤销返回 409 collection_void，找不到指定日历修订时返回 404 collection_calendar。首月或日历跨度不符返回 409 collection_window。

weights 是 1–24 个零或正整数字符串，每个最多十二位、无多余前导零；合计必须大于零。用发票金额乘累计权重，除以总权重，HALF_EVEN 取到分。每期金额取本期与上期累计金额之差。权重为零的月份照常列出。回执含 invoice、schedule、revision、start、convention、principal 和 installments。principal 和各期 minor 都是十进制整分字符串。按月份顺序返回每期 period、date（当地催收日期）、due（UTC 整秒）和 minor。正负时区和远期日期均按同一规则换算。

在历史日历截止时刻所在的固定偏移时区加 lag 个当地自然日，lag 使用 0–31 的 JSON 整数。holidays 最多传 366 个真实 YYYY-MM-DD 日期，复算时忽略重复项和顺序。周六、周日及休市表中的日期都是非营业日。none 不调日期，following 顺延，preceding 前移。modified_following 或 modified_preceding 先沿指定方向找营业日，一旦结果越过加完 lag 的月份，改从加完 lag 的原日向反方向找营业日。日期改变后仍用日历指定的当地小时和偏移。无法表示的日期与报文格式错误均返回 422 collection_packet。

首次制单返回 201，并在试算结果上增加 plan。重复相同制单返回 200 原回执，优先于重查发票或当前日历。换内容用旧号报 409 collection_conflict，一票另开计划号报 409 collection_assigned。show 返回冻结的制单响应。statement 给出 plan、paid、outstanding、按期排列的 remaining 和按首次收款顺序排列的 payments。每笔含 payment、minor 和 reversed，未登记的计划报 404 collection_plan。

回款 minor 是正整分字符串，最多三十位数字、无前导零。先抵最早尚有余额的一期，剩余再抵下期。超过欠款报 409 collection_overpaid；失败不占回款号。首次回款返回 201 和 plan、payment、minor、outstanding。全租户共用回款号，同号同计划同金额重送返回 200 与首次回执，换计划或换金额报 409 collection_payment_conflict。撤销回款返回 200 和 plan、payment、minor、reversed=true，未知回款报 404 collection_payment。撤销保留流水，按未撤回款的合计从最早一期重分抵扣。重发已经撤回的原付款请求也不恢复款项。发票撤销后，已登记计划仍可查；可退旧款、重放旧回执，新款报 409 collection_void。催收台账独立于原发票分录、账期修订和营业应收。
