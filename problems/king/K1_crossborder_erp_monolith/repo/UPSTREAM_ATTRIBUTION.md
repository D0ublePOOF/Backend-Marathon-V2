# 来源记录

此题延续原题跨境电商多仓履约题材。旧版题材记录列有 Sanoy24/fastapi-ecommerce、borys25ol/fastapi-realworld-backend 和 epogrebnyak/abacus。此次重写的网关、数据库模式、退仓模型、Java 清分进程、报表和示例为赛题原创；未复制这些仓库的源文件或依赖。Express 由裁判机提供。

`gateway/vendor/entityTag.js` 的强实体标签算法改编自 `jshttp/etag` 的 `src/index.ts`，本地检出提交 `ea49ad3e60e0642954d277f88d9db018038717bc`。保留 MIT 许可正文于 `gateway/vendor/licenses/jshttp-etag-MIT.txt`。该实现由证据卷 HTTP 出站响应实际调用。

费用账参考 brick/money 对离散货币单位按比例分摊和余数处理的设计。运费用 Java 清分，通过 Python 读取真实出货明细和累计退件数，Node 柜台复用现有三代报文。票据归档、撤销、逐仓账本及其接口为本题实现。上游使用 MIT 许可，本题没有分发其 PHP 源文件。 [brick/money 的 Money::allocate](https://github.com/brick/money/blob/main/src/Money.php)

## K1 月末对账的新场景

- 仓库先发出缺货件，收货补价后再退货，旧系统可能取错退回的成本。Odoo 有对应的修复记录。海桐据此设计了先发后补、退回再售和关账后补价的账务案例。[Odoo 的退货估价修复](https://mergebot.odoo.com/odoo/odoo/pull/88172)
- 银行对账要把一张回单同营业账里的收付逐笔对上，只有可确认的款项才能过账。海桐使用自行规定的整单匹配顺序、人工认领和历史底稿。[Business Central 银行对账说明](https://learn.microsoft.com/en-us/dynamics365/business-central/bank-how-reconcile-bank-accounts-separately)
- GS1 EPCIS 用输入和输出批次记录混装、加工等转换，也有更正旧事件的表示方法。题中的件数上下限、出证明细和冻结规则由海桐的公开手册规定。[GS1 转换事件定义](https://ref.gs1.org/epcis/TransformationEvent) · [GS1 的混装记录示例](https://github.com/gs1/EPCIS/blob/master/JSON/Example_9.6.4-TransformationEvent.jsonld)

## K1 召回追偿

Odoo 的部分核销案例记录了同一批凭据在不同结算顺序下出现不同的剩余金额。海桐用这个故障现象设计报价和重印的交接场景。召回件数、赔付顺序和三份账的截止按本题的业务手册执行，相关实现由题库作者编写。[Odoo 的部分核销问题](https://github.com/odoo/odoo/issues/37469)

## 联保卷和互助基金

一张付款凭证事后更改分摊，原付款与账簿记录可能对不上。海桐把这类问题用在换签后重算基金及重印原卷的场景。份额、到期次序和签卷的具体规则见题内约款，项目未引入 ERPNext 的代码。[ERPNext 付款分摊更正案例](https://github.com/frappe/erpnext/issues/55226)

按份额分整分时，MoneyPHP 的金额分配实现处理了余数。海桐的共有货损以整箱计价，再将整分归给持有该箱的货主；代码由题库作者编写。[MoneyPHP 的金额分配实现](https://github.com/moneyphp/money/blob/master/src/Money.php)
