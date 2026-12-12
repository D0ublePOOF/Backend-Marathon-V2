# 银行联票托收和跨期查账

同一客户有几张不同账期的已开发票，可以签在一份托收簿下。营业发票仍走原柜台，银行只在本簿上销账。入口 POST /trust/v3/{open,post,return,view,copy,bridge}；v1 把 tenant、book、ticket、amount 写作 account、folio、slip、minor，v2 写作 namespace、binder、voucher、paid。顶层也可使用正规字段，同时给两个同义字段退 422 trust_packet。版本或操作不存在退 404 operation。所有业务号都是非空文本，保留空格和 Unicode，整分和权重在单据上写无前导零的十进制字符串。

open 交 tenant、book 和 1–30 行 lines，各行 invoice、group、rank（0–31 的整数）、weight（正整数，最多 18 位）。按本租户有效发票取原始金额，首次返回 201，{book,lines}，行按 rank 和 invoice 的 UTF-8 字节排列，增加 original（整分）。有重票或坏值退 422 trust_packet；未知或作废发票退 409 trust_invoice。每票只可归一个簿，重复抵押退 409 trust_pledged，整批作废。重送同号同签条（行可换序）取首次回执 200，即使发票后来已冲销；改条款退 409 trust_conflict。签件后各笔都按原额办，不回写营业发票和应收总账。

post 收款交 book、ticket、day、amount 和 groups（非空、不重复的签约组名单，次序无关）；return 退票同样交 book、ticket、day、amount，另交 parent 指明该簿上的原收款。业务日为真实 YYYY-MM-DD。款额为正整分，最多 30 位。先销低 rank；同 rank 在获准组内按 weight 精确分摊到分。凡比例份额达到或超过未销余额，先填足这些票，从总款减去后用其余权重重新分。最后一批不足一分的尾数按余数从大到小补，同余按 invoice 原文 UTF-8 小者先。无欠款的签条得零。全部交款须有去向；超额收或组不在约内退 409 trust_capacity。退款只认 parent 当时实际销过的票；从原入账行的末尾倒着退，分次退接上次的位置。找不到原款、退款早于原款或累计退款超额均退 409 trust_return。共享同日时先后按收件序号。

新收退先试把该笔插入业务日与收件序号的顺序，再从头核算。若使已受理的任何后一笔无法兑现，整笔退 409 trust_history，不留收件序号，票号仍可用。以前已收的回执保留原文。成功首次 201，回执含 book、ticket、serial（本簿从 1 起）、day、allocation，allocation 以签条顺序列出本笔触及的 {invoice,minor}，用带符号的整分字符串。重复同意图优先于重新试算，返回 200 和首次回执；同一簿用同号改意图退 409 trust_conflict。copy 交 book、ticket 取原回执，未知退 404 trust_ticket。同簿并发由数据库决定收件顺序。

view 按 book、day 和 cut 查账，cut 是当时已收到的最后序号（从 0 起，可省略取最新）。同时满足日和收件界限的记录按业务日重算。返回 {book,day,cut,lines,paid,due}，每行 {invoice,paid,due}，金额一律写文本。未知簿退 404 trust_book，超前 cut 退 409 trust_cut。bridge 交 book、start、end、oldCut、newCut，两个区间都不可倒序。给财务逐票解释期初到期末销款差异。返回 {book,lines}，行含 invoice、opening、business、late、overlap、closing。先固定旧收件界限只推业务日，得到 business；再固定旧业务日只推收件界限，得到 late；两个界限都推完后扣掉已解释部分，剩余归 overlap。零额、负额和原签次序照打。

旧银行备份以 db/schema/33_trust.sql 的列为准。terms 存已签的 lines（含 original）；events.intent 存规范化的 {kind,ticket,day,amount,groups} 或带 parent 的退款，groups 排序，receipt 存首次返回的整张回执。原银行可以只交这些表。柜台须能直接读旧簿、续收或跨月打印。
