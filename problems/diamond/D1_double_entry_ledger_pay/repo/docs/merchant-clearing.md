# 商户托收簿 · 夜班交割规程

会计在封存凭证后另做一份托收簿。簿上只有签约商户收到的本金，手续费和本商户付给别人的钱不进簿。每份簿都要能还原哪些票补了哪张应收单。旧簿、营业余额和银行差异单各自留档。

纸带读头和新旧柜台的字段换算已经接通。报来原始纸带时，网关会先核版次范围与逐行控制数，再以规范的历史带交给托收台。退票和续簿仍须凭已入档的业务材料办理。

## 柜台票据

下列命令走原有 JSONL 网关，沿用 ok/code。成功返回的最外层还有 ok:true。所有编号为 1–96 个字符的非空字符串。输入的整分和修订号使用不超过 30 位的非负十进制串，接受前导零。金额输出用规范十进制串。顺序按 Unicode 码点，不随票据进入网关的行序改变。

| 操作 | 输入与成功回单 |
|---|---|
| remitMandate | 输入 plan、merchant、bills。每行含 id、pool、rank、weight、face。回单为 plan、merchant、bills，按 id 排序。rank 是 0–99 整数，weight 是 1–100 整数，face 是正整分。id 在簿内唯一。 |
| remitArchive | 已封历史带的 tape、merchant、revision、events。返回 tape、merchant、revision、events，按 rev 数值排列。事件为 rev、ref、kind、from、to、principal、origin，kind 为 P 或 R。正本金、非零版次，版次和票号各自唯一；origin 在 P 时是 null，在 R 时是原号。退票沿用原票的 from 与 to。 |
| remitApply | 输入 roll、plan、source、routes、parent。source 恰含 batch 或 tape 一项。routes 按付款方给出 payer、pool；每个付款方一行。parent 是上期 roll，开新簿为 null。回单为 roll、plan、merchant、revision、parent、bills、receipts、held、applied、excess。 |
| remitRead | 输入 roll，读回首次完工的回单。 |
| remitTrace | 输入 roll、ref。回单为 roll、ref、events。逐条列出这张原票及其退回的动作，含 rev、ref、kind、principal、shares、excess。shares 按 bill 排列，每行 bill、amount，退回金额和余款均记负数。查询退票号时追溯到原付款号，回包 ref 为原付款号。没有记录报 MISSING。 |
| remitCompare | 输入 before、after，两份须在同一条续簿链，允许同卷。返回 before、after、rows、applied、excess。rows 只列期间占款有变的票，按 id 排列，每行 id、before、after、delta；两个汇总也是期间净变动。逆序或旁支报 LINEAGE。 |

纸带终端 legacyRemit 用 sheet、contract、folio（即 batch）、cassette（即 tape）、previous、lines 代替 roll、plan、source、parent、routes。folio 和 cassette 只能填一个。每条 line 用 drawer、tray 对应 payer、pool。跨终端换序、补零等价的重发取首次结果，改了登记内容报 CONFLICT。找不到单据报 MISSING，输入不能成单报 INVALID。已经登记的计划与历史带都是不可变的。

## 从日切凭证到应收单

取已发布日切中的全部凭证，按盖戳修订入账。来自历史带时只看带头水位内的行，超出卷头的行属于坏带，报 INVALID。封卷状态 pending、superseded 分别报 PENDING、SUPERSEDED。撤销凭证的来往户按原付款户与原收款户解释。在两种来源之间续簿时，两端认定的历史须一致。把新来源截到上期卷头后，所有相关商户原票、冲正票和它们的内容须与上期一致，否则报 HISTORY。水位不得倒退；持续使用同一计划和相同的付款方路由，改动报 LINEAGE。子卷可以并排从同一父卷起算。

路由找不到就把本金留作余款，已路由的款只能补同池的应收单。rank 小的票先补，同级按 weight 比例分整分。满额的票先退出，把它多分的份额还给同级；将剩下的整分按分数余数从大到小补齐，同余数由 id 小的先拿。上一档仍未补满，不得越到下一档。所有可补票已满时，余款保存在原收款凭据上。之后新到款独立分配。

银行退回哪张原票，就精确撤掉哪次占款及那次余款。即使后来其他票已经补上，也保留当时的分配记录。找不到自己的原票、向同一原票退两次或金额、来往户对不齐，报 RECONCILE，不占卷号。过滤其他商户时也要识别冒用本网点原票号的退回。所有操作均不得改营业修订。

完工回单中 bills 按 id，字段 id、face、paid、open；receipts 是相关原付款张数，held 是仍未退回的原付款张数。applied 为各票已占整分，excess 为在手余款。原票轨迹可跨期查询，行按修订号输出。重复成卷返回原回单，改来源或登记参数报 CONFLICT。用相同卷号并发出卷只能留下一个身份。

## 银行最终入账通知

remitAdvice 收 roll、advice、lines，每行 ref、applied、excess。按每张原票核金额，同时列出已退原票（净额均为零）。缺行、多行、占款不同和余款不同均须报告。成功回单含 roll、advice、state（matched 或 exceptions）、expected 与 actual（各含 applied、excess 总额）、differences。差异行按 ref 排列，含 ref、issues、expected、actual；缺边为 null，其余边为两个金额。issues 依次记 applied、excess，缺行或多行只记 missing 或 unexpected。相同卷和银行通知号绑定规范化的全部行。

## 纸带校验栏

legacyRemitTape 用 cassette、counter、base、last、rows 登记同一历史带。base、last 是版次。按纸带次序将每行正整数字符串 gap 累加到 base 得到该行 rev，最后一行允许早于 last。bill、drawer 对应 ref、from，to 为 counter。正 yuan 表示收款，负 yuan 退 original。元字符串允许 1–28 位整数和可选的一至两位小数。每行 control 是从带头零开始累计到该行的有符号元金额。越界、账栏不符、零额、缺原号或在收款行写原号都退整带，按 INVALID 处理。
