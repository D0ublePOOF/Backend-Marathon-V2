# 口岸账册审单

三个柜台都支持 `/vN/clearance-draft`、`/vN/clearance-seal`、`/vN/clearance-view` 和 `/vN/clearance-audit`，使用 POST。必填 `tenant`、`packet`。制单加 `revision`，复核加 `revision` 与 `digest`。v1 还可用 `envelope`、`cutoff`、`seal`，v2 可用 `packet_id`、`book_revision`、`checksum`。档案号保留原文。标准及代际别名并存时值必须相同。制单和复核的工作台分别按协议记录为 `counter`、`desktop`、`office`。

制单冻结当前修订号、整分净额、逐仓余量及分录笔数，精确金额返回字符串。首次制单必须使用当前修订号。同一档案号及相同修订号重发返回现有档案，不重复记审计，变更修订号返回 409 `packet_conflict`。制单或复核不推进营业账修订号。

制单凭证包含小写 SHA-256。哈希输入为 UTF-8 JSON 数组 `[tenant, packet, revision, [[warehouse, units], ...]]`，仓名按 Unicode 码点排序，无空白，不转义非 ASCII，然后 LF。再接按落账顺序的每笔有符号整分十进制文本及 LF。

复核匹配修订号和哈希且此修订仍为当前时，档案从 `review` 变为 `sealed`，`sealed_revision` 记录复核时营业账版本。审计记录只各一条 `draft`、`seal`。精确重放已封存档案返回该档案，即使营业账已推进。凭证或申请版本不符返回 409 `packet_conflict`，营业账已推进但仍未封存返回 409 `stale_packet`。读取与审计不受后续营业账变化影响；未知档案返回 404 `unknown_packet`。

档案响应包含 `packet`、`revision`、`digest`、`state`、`sealed_revision`、`net`、`stock`、`posting_count`。审计返回 `packet` 和 `events`，每条记录 `phase`、`station`、`revision`。

## 合规证据卷

`/vN/clearance-evidence` 返回制单时同时冻结的四类记录，顺序为 sale、return、settlement、move。前三类分别按 doc、ref、ref 升序，最后一类按移动记账序。后续收货、退货、结单及封档不得改变证据卷。证据卷的行包括 `ordinal`（从 1 开始）、`bucket`、`record`。响应包含 `packet`、`revision`、`evidence_digest`、`count`（全卷行数）、`rows`、`next`（末页为 null），HTTP ETag 按 UTF-8 响应正文的字节数和 SHA-256 生成。

新版输入可选 `limit`（1–100，默认 50）与 `after`（上页 `next`）。v1 可使用 `max`、`cursor`，v2 可使用 `page_size`、`bookmark`。游标绑定原档卷，跨档卷返回 409 `evidence_conflict`。

`evidence_digest` 是 `[tenant, packet, revision]` 及按顺序排列的 `[bucket, record]`，每项压成按键排序的 ASCII JSON 后追加 LF，再取整段 SHA-256 小写十六进制。原口岸封签保持现有规格。

## 监管双源盘差

`/vN/recount-stage` 接收 tenant、packet、recount、revision、lines；每行 warehouse 和 units，后者是 0–9223372036854775807 的十进制字符串。最多 512 条，重复仓号拒绝。v1 可用 envelope、paper、cutoff、shelves，行内 depot/quantity；v2 用 packet_id、count_no、book_revision、scans，行内 bin/scanned。仓名和编号保留原文。

登记盘点时，先校验字段和仓行。输入合法后，先查同一租户、档案号和盘点号的既有单据。已有单据且修订、逐仓实盘数相同，直接返回原盘点。仓行换序、数量补零和换柜台不改变这份内容。同键改修订或改仓行内容，返回 409 `recount_conflict`。

首次登记依次核对档案、修订和封存状态。档案不存在，返回 404 `unknown_packet`。档案存在但申请修订与档案修订不同，返回 409 `recount_conflict`。修订相同但档案仍是 `review`，返回 409 `unsealed_packet`。通过这三步后对照封存库存；即使营业账后来出过货，也可以登记原版次的盘点。拒绝登记不占用盘点号。

按仓名排序输出 warehouse、expected、observed、difference、kind（两边同值 aligned，有差 count，缺少盘点 missing，陌生仓 unexpected）。不存在的一侧为 null，差值以零补齐；金额数量和两个合计均以十进制字符串表示。

`/vN/recount-approve` 以 tenant、packet、recount、revision、digest 确认，v1 的 digest 别名 counter_seal，v2 为 checksum。先校验归档修订和摘要，营业已推进时标记 superseded，仍同修订为 matched 或 differences。结论只可写一次，重试返回原结果。盘差不写营业库存、移动或修订。`recount-view` 和 `recount-audit` 按 tenant、packet、recount 查询，审计记录首次 stage 和 approve 的柜台与冻结修订。

查询或批准不存在的盘点，返回 404 `unknown_recount`。批准既有盘点时，修订或摘要和登记内容不同，返回 409 `recount_conflict`。只有两者都匹配才判断是否已经批准，以及营业账是否已推进。

摘要与证据卷的逐行生成相同，首帧为 `[tenant,[packet,recount],revision]`，每行帧为 `[warehouse,expected,observed,difference,kind]`。

## 口岸交班整卷

`handoff-freeze` 接收同一租户的 handoff、packet、recount、revision。按已封存档案、已审批盘差（matched/differences）及冻结证据生成整卷。盘差和档案的引用修订相同。计算时核对仓位与移动、订单与退款、结单和凭证，而不是读取实时营业屏。同时从逐仓盘差复算数量、分类、合计与盘点封签。证据或对账失衡返回 inconsistent_handoff。首办柜台及首次生成的内容永久保留。和同一交班号对应的源物料发生变化时返回 handoff_conflict。无合法档案或盘差不能新建。

`handoff-ack` 接收 handoff、revision、digest 和可选 note（最多 240 字）。修订、摘要、备注语义一致的再次确认重放，任何不一致返回 handoff_conflict。`handoff-view` 只接受 handoff。v1 的别名依次为 folio、envelope、paper、cutoff、seal、memo；v2 依次为 file_id、packet_id、count_no、book_revision、checksum、stamp。

响应包含 handoff、packet、recount、revision、digest、station、document、acknowledgement。document 有 packet（封档响应）、recount（已审批响应）、evidence_digest、counts（四类行计数）和 rows（证据卷全部行）。确认前 acknowledgement 为 null，确认后为 revision、digest、note、station。整卷摘要使用证据卷哈希规则，首帧为 `[tenant,[packet,recount,handoff],revision]`，接 packet、recount、evidence_digest、counts，再逐行接 rows。

首次冻结交班时，依次查清关档案和盘点，缺少哪份便返回相应的 404。两份都存在，但档案尚未封存，或盘点处于 review、superseded，返回 409 `handoff_not_ready`。状态合格后才比对申请修订，不符返回 409 `handoff_conflict`。查阅或确认不存在的交班返回 404 `unknown_handoff`。

## 口岸的联保附页

海关留一份签卷金额和基金账的对照件。每张随单凭据报基金、联办卷、签发版和核账日。金额栏抄联保原卷签的上限；支出栏抄制清关单时本基金已收材料里，核账日仍有效的那笔根扣款。当天尚无这笔支出便空着。两栏随原清关卷一起存档。基金日后接受更正、换签或退款时，清关档案员仍应能拿出当年的纸件。

随三代 `clearance-draft` 递交可选的 `pool_slips`，每项正好为 `{fund,file,edition,through}`。核账日 through 为 1 至 1000000 的整数。每卷最多 24 件，同一基金、卷和版只能附一次。各基金按自己的收文头取账。按基金、卷、版的 Unicode 码点顺序装订，同名的两本基金分别记件。重送同一份清关单要认原目录，附件可以换序；改核账日、换件或省掉原件，回 409 `packet_conflict`。新制单发现一张原卷不存在，回 404 `pool_missing`，全卷连同审计退回。清关卷的普通证据、单案索赔附页和联保附页可各自重印。

用 `clearance-evidence` 并带 `attachment="fund"` 整卷重印，回 `{packet,revision,pages}`。每页是 `{fund,file,edition,through,issued,known,charge}`。issued 是签卷 high，known 是制单时该基金收文头，charge 是当时按 through 读出的有效支出行，含原分摊和已退金额，未生效则为 null。附件形状不合或给联保整卷附页加普通分页时回 422 `pool_invalid`。历史目录在 `clearance_pool_slip(tenant,packet,fund,file,edition,as_of_day)`。有目录却少了原印页回 409 `pool_archive_missing`；当时没有附联保单的卷可印空页。
