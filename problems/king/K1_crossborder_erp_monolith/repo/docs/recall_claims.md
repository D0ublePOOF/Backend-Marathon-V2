# 召回追偿柜台办单手册

一批货混装后，保险只赔其中几个箱子。海桐要知道最少和最多还得自己赔多少钱，也要能告诉口岸，这两个数分别对应哪种实际分货结果。仓库已有来源册和采购成本账，财务已有银行单。旧账手册仍适用。

## 收件与改件

三个柜台都接受 POST。下文用 v3 的字段名。商户须先开户。案号、批号、采购票、票号和行号都按原文认，同号是否同一件事还取决于商户、卷号等所属范围。标识允许 1 到 80 个 Unicode 码点，保留前导零、大小写、组合字符和空格，拒收 U+0000 和孤立代理码点。序号和偏移须为 0 到 9007199254740991 的 JSON 整数。布尔值不能作整数。金额用十进制整分字符串，零写作 `"0"`。

`recall-file` 收 `tenant,claim,notice,base,book,statement,through,lines,covers`。每个案号单独从 `base=0` 起办，收妥回 `{claim,notice,version}`，新编号为上版加一。同一收件号换柜重发，业务内容相同就回首次回执，重送时填写的合法 base 不影响认件。原号改内容回 409 `recall_conflict`。新单据从过时的 base 起办回 409 `recall_stale`。登记时可以有在途凭据，报价时再对原账。

- `book` 是来源册，`through` 是要查的作业时点（1 到 1000000），`statement` 是这次索赔指定的银行单。
- 每行填 `{line,lot:[仓,外部批号],ticket,offset,units}`。每张表 1 到 6 行，每行至少 1 件，总计最多 12 件。行号和仓批组合各自唯一。可拆用同一采购票，两行在同一张票上占的区段 `[offset,offset+units)` 不得重叠，相邻可以。递交货行的顺序不限，出具明细时按行号的 Unicode 码点排序。
- `covers` 可以为空，最多 12 张。每张填 `{voucher,lines:[行号,…]}`。同一分票只列一次，目标行须来自本表，非空且无重复。合同上先用哪张票、同票先保哪一行都算条款。多余或缺失的业务字段、非法金额区段或数量回 422 `invalid_recall`。

## 查未赔金额

向 `report` 交 `report=recall_reserve,tenant,claim`。可带 `version` 指定登记版，可带完整 `cut={origin,cost,bank}` 指定三份账各读到哪里。省略哪个就取哪个的当前值。旧表取当时登记的册、银行单、货行、抵扣顺序及作业时点。来源按该商户、该册的收文位置，成本按该商户的收票次序，银行按该单的代次。银行初开单是第 0 代，可以没有一张到账票。超过任何一个账头回 409 `recall_cut`。不存在的案、登记版或封卷回 404 `recall_missing`。

先还原截至收文位置所知的作业记录，更正先替换旧件，再按作业时点取数。混装、拆箱、报损和留存的件数都要能在同一份物流记录里同时成立。每个目标批当时的在手件数须恰好是申报数。证据矛盾、来源缺失、成本票在该截止尚不可见、票据不是同仓采购入库、占用区段越过原票，均回 409 `recall_evidence`。

设一行在某种分货结果中有 k 件被召回，采购原票 Q 件，票上按指定成本截止查到的整票金额为 V。该行毛损是 `R(V × (offset+k) / Q) − R(V × offset / Q)` 分。R 取最近整分，恰好半分时取偶数。采购总额可达 30 位，只接受非负金额。后补的调价只对能看到它的成本截止生效。

指定的银行单必须是人民币收款（`CNY`、`in`），否则回 409 `recall_evidence`。只有该代已经结账、且结算行实际列入 `applied` 的凭证才按原封存票面抵扣。开单、可能匹配、人工暂认和悬款都还不能抵。指定单存在但某张分票没兑现时该票算零。按合同顺序逐票、逐行抵当行尚欠的毛损，余额用完即止。剩钱留账，不挪给合同以外的行。

对每一种可同时成立的分货结果算完抵扣，再取总未赔额的上下限。两端各自有多种同价结果时，按行号次序比较各行的召回件数，取字典序最小的一组。报价回 `{claim,version,cut,low,high,lower,upper}`。两份明细都包含所有行，每行 `{line,marked,gross,covered,net}`。marked 为件数，其余三个数为整分字符串。

## 封卷、入账和签收

`recall-seal` 收 `tenant,claim,edition,version,cut`。新卷只用现登记版和当前三处截止，过时回 409 `recall_stale`。证据不足时原卷号仍可用。全部核对通过后，把整份报价连同顺序一次封妥。回执在报价上增加 `edition,serial,previous,delta`。同案 serial 从 1 起连号，previous 为上一封卷号，首封为 null。delta 是本封 high 减上封 high，首封减零，负数和零都可入账。同一卷号重送先认旧卷，版和截止相同就回首次原件，改了任何一处回 409 `recall_conflict`。用 `recall-copy` 加 `tenant,claim,edition` 随时重印。补票、重启和换柜后仍应是同一件。

`recall-apply` 与 `recall-ack` 均收 `tenant,claim,edition,delivery`。apply 先查封卷，再查本商户的投递号。若此号已被其他卷首次入账占用，回 409 `recall_delivery`。本卷此前已入账，持原号或另一未占用的号重发，回首次过账回执，新号仍可用于别卷。新过账要等同案前卷已入账，未入回 409 `recall_predecessor`。回执为 `{claim,edition,serial,delivery,delta,balance}`，balance 是同案累计准备金。隔柜同时投递或回包丢失重送，都只能入一次账。

ack 按首次过账的投递号签收，回该次回执，重复签收可重印。尚未过账或号码不合回 409 `recall_ack`。前一张未签收时，下一张仍可按序入账。没有封卷时这两项均先回 404 `recall_missing`。`report=recall_postings` 加 `tenant,claim`，返回 `{claim,balance,posted,pending}`，两列分别按封卷顺序列出已过账的卷、所有未签收的卷。同一卷可以同时出现在两列中。登记、报价、签收和理赔准备金均不改变仓库营业修订。另一柜或另一进程的变动要能查到。

## 口岸清关附页

`clearance-draft` 可随原单带 `recall_slips`，每项正好是 `{claim,edition}`。同一商户最多附 24 份，允许一案多版，相同案和版只可列一次。按案号、卷号的 Unicode 码点顺序装订。制单当时每份索赔封卷都必须存在，缺一份回 404 `recall_missing`，全卷退回，连审计记录和卷号都不占。形状有误回 422 `invalid_recall`。原号同修订重送须附同一批原件，次序可调，替换或省掉原来的附件回 409 `packet_conflict`。

`clearance-evidence` 随原商户和卷号带 `attachment="recall"`，重印 `{packet,revision,pages}`。每页是 `{claim,edition,high,delta,posted,acknowledged}`，后两项是制清关单时是否已入账、已签收。不能把后来过账或签收的状态补到旧纸上。此种附页整卷重印，若同时给普通分页字段或未知附件名回 422 `invalid_recall`。不带 attachment 时仍走原来的营业证据卷。老清关卷没挂过索赔原件可印空页；卷内留有附件目录却遗失原页时应回 409 `recall_archive_missing`，普通营业证据仍可查。

## 旧柜台的表头

v1、v2 同样可交规范字段。并列表头时，两套写法须描述同一内容，矛盾时回 400 `invalid_request`。v1 的旧仓名和批号必须成对出现。下表每列对应同一组字段，三份截止可按行内别名或规范名交。

| 用途 | 规范名 | v1 | v2 |
|---|---|---|---|
| 商户、案号、收件号、基础版 | tenant, claim, notice, base | merchant, case_no, change_no, prior | account, claim_id, form_ref, base_version |
| 三份来源、两张明细 | book, statement, through, lines, covers | batch_book, bank_sheet, work_to, cargo, coverage | book_id, statement_id, through_no, cargo_rows, voucher_rows |
| 卷号、登记版、截止、投递号 | edition, version, cut, delivery | folio, form_no, source_as_of, courier | edition_id, form_version, source_cut, delivery_id |
| 行号、仓批、采购票、起件、件数 | line, lot, ticket, offset, units | ref, depot 和 batch, purchase, start, qty | row_id, location, purchase_id, first_piece, piece_count |
| 分票号、抵扣顺序 | voucher, lines | payment, priority | voucher_id, line_order |
| 来源、成本、银行截止 | origin, cost, bank | received, valued, matched | origin_seq, cost_seq, bank_gen |

## 接上次的交班库

在旧柜台交接的 SQLite 库上继续办件。已受理的 `recall_form(tenant,claim,version,notice,body)` 用 JSON 保存 book、statement、through、lines、covers。历史 JSON 的缩进、键顺序和货行排列都可能不同。已签的 `recall_seal(tenant,claim,edition,serial,version,document)` 存首次完整封卷。`recall_posting(tenant,claim,edition,delivery,receipt)` 和 `recall_acknowledgement(tenant,claim,edition)` 分开交接。清关卷的既有附件目录是 `clearance_claim_pages(tenant,packet,claim,edition)`。交接后，已认的单、未签的差额和缺页说明都要能接着办理。
