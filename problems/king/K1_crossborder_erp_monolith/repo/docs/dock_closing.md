# 退货口岸结单

`settle` 的字段为 `tenant`、`return_ref`、`destination`、`rate`、`revision`。v1 可用 `rma`、`dock`、`fx`、`cutoff`。v2 可用 `receiving_depot`、`book_revision`，也接受标准字段。保留退货单号原文。汇率为正十进制文本，与接单汇率用同样的精确处理。

首次结单要求 `revision` 是当前账册修订号。结单将退货时归还的每一批实物库存从原仓调到指定收货仓。同仓无需调拨。若任一原仓的可用库存不足，返回 409 `dock_stock_changed` 并完整撤销该次操作。调拨逐笔记录为 `dock-out` 和 `dock-in`，财务销售与冲销账保持原样。折算差异 `variance` 为退货贷记乘指定汇率后按半偶舍入至整分，再减去原贷记，返回有符号整型字符串。

返回 `return_ref`、`destination`、规范化 `rate`、`variance` 与新的 `revision`。同一退货结单同目的仓同数值汇率重放返回首次回执，即使当前修订号已推进。目的仓或费率变化返回 409 `document_conflict`。首次提交用旧修订号返回 409 `stale_book`。未知退货单/收货仓返回 404 `unknown_return` / `unknown_dock`。`dock_closing` 报表按结单修订号列出确认，和两台柜机对账口径一致。

## 夜班批结

三代 `/vN/closeout-commit` 接收 tenant、closeout、revision 以及有序 dispatches（1–100 行），每行 return_ref、destination、rate。费率须用非负十进制字符串，最多 8 位小数。v1 可改用 folder、cutoff、slips，行内 rma、dock、fx。v2 可改用 batch_id、book_revision、entries，行内 credit_no、receiving_depot、exchange_rate。

首次批结需当前营业修订。按登记顺序逐行校验和模拟移库，同时核对原退件数量、可用仓量和既有结案。任一无效立即拒绝整批，不得修改库存、移动、凭证或修订。允许后一行使用前一行刚移入前仓的可用库存。一张退件单只可结算一次。成功批结增加一次营业修订，所有行及已有查询均可看到相同修订。单号和输入有序语义相同可跨柜台重放，即使账面推进。不一致返回 `document_conflict`。

`/vN/closeout-view` 只需 tenant 和 closeout。该批次从未成功办理时返回 404 `unknown_closeout`。回执返回 closeout、base_revision、revision、variance（各行精确差额之和，整分字符串）、首办柜台 station 和 dispatches。各行有 line（从 1 起）、ref、destination、rate、variance、units、按来源升序的 moves（source、destination、units）。

## 夜班补偿

`/vN/closeout-recovery-commit` 接收 tenant、closeout、recovery、revision、reason。每一批原结单最多接受一次补偿，补偿单号在租户内唯一。原因非空，最多 250 字。v1 可用 folder、repair、cutoff、note；v2 可用 batch_id、repair_id、book_revision、comment。

以当前修订作为前置，逆着原行与行内调拨的顺序模拟反向移库。中途库存不足时整份拒绝，不落账。成功只推进一次修订，逐笔保留正负仓变和原结单每条汇差的相反数；汇总保持任意精度。原结单、原退货、原封档不可被补偿覆盖。相同补偿号相同原单、修订、原因永久重放，冲突返回 document_conflict；原单已由其他补偿单复原返回 closeout_already_recovered。

`/vN/closeout-recovery-view` 以 tenant、closeout、recovery 查询。响应含请求标识、base_revision、revision、reason、variance、station；dispatches 按原行倒序给出原行号 line、ref、反向 variance；moves 按原行倒序和补偿发生次序给出 line、warehouse、正负 units。

## 已结案汇差的更正

收货仓已经签收，一周后才收到新的结汇费率时，柜台在原来的 `settle` 报文上加 `amendment`，例如 `{"memo":"港口补记 7","after":12}`。三代柜台仍按原规则传 `tenant/return_ref/destination/rate/revision` 或已有别名，新增对象的字段名相同。它必须带更正号 `memo` 和前一记账修订 `after`，另外可按下文登记业务生效日或撤销对象。更正号保留原文，不能为空或全为空白，最多 96 个 UTF-8 字节。前序是正 JSON 整数，本次提交的营业修订是非负 JSON 整数。新汇率为正十进制字符串，整数 1 至 12 位、小数最多 8 位，不用指数、正号或多余的整数前导零。这几项格式不合返回 422 `invalid_amendment`。

先按商户查更正号。已经登记时，原退件号、原签收仓、数值汇率、前序四项相同就重印首次回执，此时输入的营业修订可以已经过期。改了这四项的任一项，返回 409 `amendment_conflict`。首次用一个更正号时，按以下顺序核对。原退件未办过单独结单或批结，返回 404 `unknown_settlement`。仓库不是原签收仓，返回 409 `amend_destination`。前序必须是这张退件最新的有效更正修订；尚无更正时取原结单修订。不符返回 409 `amend_predecessor`。最后才比本次营业修订，过期返回 409 `stale_book`。失败不占更正号。

首次成功只前进一次营业修订。用原退件贷项乘新汇率，按 HALF_EVEN 取到整分，再减原贷项，得到新的有效汇差 `variance`。本次追记的 `delta` 等于新有效汇差减前一有效汇差。首笔以原结单汇差作比较。相同费率也可开具零差额更正。原销售、贷项、签收仓、实物库存、移动记录、分录笔数和原结单回执照旧。两台柜台从同一前序同时交来不同更正号，先提交的一笔生效，后到的一笔按上述顺序退回。

更正回执字段为 `memo/return_ref/destination/rate/previous/base_revision/revision/delta/variance`。其中 `previous` 是前序修订，`base_revision` 是办理前的营业修订，`rate` 去小数尾零，两个金额都是有符号整分字符串。口岸制卷时，如果某张结单已有更正，就在它的 settlement 证据行加 `amendments`，按生效修订列该单所有完整更正回执。没有更正时沿用原字段。证据行仍是一张原结单占一行，原字段取原签单。卷的行数、原有排序、摘要和冻结规则照旧。更正前和两次更正之间已制的卷不会再补写。

## 按生效日和知悉修订查汇差

财务要分别回答“那天该用什么汇率”和“当时已经收到哪些柜单”。营业修订记录系统什么时候知道一张单，由入账时确定。更正对象里可另填 `effective_day`，写成真实的 `YYYY-MM-DD` 日历日期。它可以比已经登记的生效日早，也可以晚；一张同号更正换了日期就算改了内容。同一退件的 `after` 仍指向最后一张已登记的更正或撤销，跟新报的生效日先后无关。原结单以及没有日期的旧更正共同构成年代较早的基础记录。

要撤掉一条已经登记的带日期指令，在新更正对象里填 `voids`，值为被撤更正号，保留原文。它和 `effective_day` 只能选一个，也可两个都不填。新单照旧有自己的 `memo`、`after`、营业修订及原签收仓；请求的 `rate` 填被撤指令登记时的数值汇率。按已有规则检查新更正号、原结单、目的仓、前序和营业修订，再查待撤对象。目标须是同一退件上仍有效的带日期更正，费率也须相符；撤空、重复撤、跨单撤或想撤销一张撤销单，返回 409 `amend_target`。空白或超长目标号、无效日历日期或两种字段同时出现，返回 422 `invalid_amendment`。同号改日期或撤销对象返回 409 `amendment_conflict`。失败不记账。

更正回执带本次实际提供的 `effective_day` 或 `voids`。撤销后，营业汇差取按登记顺序最后一张未撤销的费率指令；没有这样的更正时取最初结单。撤销回执的 `rate` 保留待撤费率，`variance` 是撤后营业汇差，`delta` 是它与撤前营业汇差的差额。撤的是中间一张，营业汇差可能原样不动，重开的历史日期仍会变化。原结单和已制证据卷始终保留原件。

三代柜台都用 `report`，填 `report="dock_asof"`、`from`、`through` 和可选 `known`。起止日期都包含当天。`known` 是截至哪次营业修订，只取不晚于该修订的原结单、更正及撤销；不填就用这次查询读到的当前修订。日期区间无效或修订格式不对返回 422 `invalid_period`，要求未来的修订返回 409 `stale_book`。

对查询区间内的一天，在该知悉修订内去掉已被撤掉的指令，再取不晚于该日的最晚生效日期。同一生效日期多次改签，则取还有效的最后登记者。没有这样的日期就取最后登记的无日期更正，若也没有就取原结单。尚未签收的退件不列。同一退件连续几天如果依据同一张凭证，合成一段；新旧凭证即使报相同汇率和金额，也要分段。每段裁到查询区间内。

例如原结单在修订 3 登记，修订 4 收到 4 月 10 日起生效的甲单，修订 5 才收到 4 月 2 日起生效的乙单。查 4 月 9 日至 10 日，以修订 4 所知，9 日取原单、10 日取甲；以修订 5 所知，9 日改取乙，10 日仍取甲。

回执含 `from/through/known/rows`，按退件号升序。每行含 `ref/destination/periods`。每段按日期升序给 `from/through/memo/rate/variance/recorded`；取原结单时 `memo` 为 null，`recorded` 是这张来源凭证的入账修订。读报不记账。

制清关档案时可在 `clearance-draft` 加 `window={"from":"起日","through":"止日"}`。首次制单同时冻结这份区间报告，知悉修订等于制单修订，普通封档回单字段照旧。以 `report="dock_asof"`、`packet` 读取这个附件，不能混传日期或 `known`。查不到档案报 404 `unknown_packet`，档案原本没有区间附件报 409 `packet_conflict`。同一档案号重印须保留当初是否带窗口和原起止日，改它报 409 `packet_conflict`。后到的更正或撤销只改变按较新知悉修订重开的报告。
