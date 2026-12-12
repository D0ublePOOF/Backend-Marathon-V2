# 清分接入协议（批处理台）

运行 `node gateway/main.js 文件路径` 会打开该 SQLite 账本。每行输入或输出一个 UTF-8 JSON 对象。调用方必须等待本行响应后再关闭进程；不同实例可以打开同一账本。每个文件代表一个独立账套。

`open` 创建账户，字段 `account, opening`，成功返回余额。内部手续费账户 `@fees` 已预置。`post` 的字段为 `ref, from, to, amount, fee`，币种为人民币，所有金额以十进制整分字符串传输。单账户余额和单笔金额上限为 999999999999999999 分。扣款方承担本金和手续费。重复业务号的完全相同过账返回首次回执；改变任一参与方、本金或手续费返回 CONFLICT。余额不足返回 FUNDS。失败不产生凭证。

`legacyPay` 接受 `bill, payer, payee, yuan, charge`，其中后两项为元字符串，允许零至两位小数。新旧入口共用业务号。冲正 `reverse` 接受 `ref, undo`，撤销原票中所有分录；同一撤销号重投成功，同一原票的另一个撤销号返回 REVERSED。如果冲正会使任何账户为负，返回 FUNDS，保留可重试状态。

`balance` 读取 `account` 的余额，返回 `{ok:true, balance:"..."}`。`statement` 按 `ref` 返回 `legs`（原票或撤销票），每行有 `account,delta`。所有可见分录相加为零。读余额和流水必须反映其他实例已确认的写入。可用 `report` + `name` 查询内置对账清单。错误统一返回 `{ok:false, code:"..."}`。

## 日切交班

- `closingPreview` 接受 `batch`，在同一个读写事务中捕获账套修订号和按账户排序的会计快照。同批次重试读取原始快照。`closingRead` 只读该快照，未知批次返回 `MISSING`。
- 成功回执含 `batch, revision, state, total, fees, posted, reversed, accounts`。`accounts` 每行记录 `account, opening, movement, balance`，包括 `@fees`。金额以整分十进制字符串提供，`movement` 可为负。总额可超过单账户余额甚至 SQLite 的整数范围。总额等于所有账户余额之和，手续费合计等于 `@fees` 当前余额。`posted` 和 `reversed` 是各类凭证数。每个新建账户、新过账及新冲正各递增修订号一次，拒绝或重复请求不递增修订号。
- `closingCommit` 接受 `batch, revision`，历史 `legacyClose` 使用 `sheet, serial`。两种入口均接受十进制修订号字符串与前导零，范围是 0–9223372036854775807。相同批次但传入另一修订号时返回 `CONFLICT`；非法串或数字类型返回 `INVALID`。
- 同修订号提交时，如果其后没有账户或凭证变动，状态从 `pending` 转为 `published`。否则转为 `superseded`。已结案批次在后续重试或其他柜台重启后返回原状态。日切不写当前余额、不追加凭证。

## 银行对账单

- 最新 `bankStage` 接收 `batch, upload, rows`。rows 最多 256 行，行内为 `account, balance`，金额字段使用整分字符串。旧 `legacyBankStage` 使用 `sheet, tape, slips`，行内为 `wallet, yuan`。同一账户的重复行返回 INVALID。未知日切返回 MISSING；当前账套不认识的账户可进入差异表。
- 日切批次和银行单号共同标识一份对账单。同批次同单号，逐户金额完全一致且行排列任意时复用旧单，任一账户或金额不同返回 CONFLICT。`bankRead` 输入 `batch, upload` 读取保存的对账回执。
- `bankPublish` 接收 `batch, upload, revision`，修订号格式同日切提交。不等于银行单对应的日切修订号返回 CONFLICT；该日切待结案且水位仍相符时返回 PENDING。日切已作废或者营业账水位已变更时结案为 superseded。其他情况下核对日切快照，吻合为 matched，存在余额差为 exceptions，结案后永久保留首次结果。不得变更营业账。
- 成功回执包含 `batch, upload, revision, state, count, differences`。差异按账户排序，每行 `account, expected, actual, kind, difference`。无本账或无银行行的 expected、actual 分别为 null，其余金额为整分字符串。差值是实际减预计，缺失边视为零。三类差异为 missing、unexpected、amount。

## 冻结凭证导出

- `closingLedger` 接收 `batch`、可选整数 `limit`（1 至 100，默认 25）与上页 `next` 的不透明 `after`。旧 `legacyClosingLedger` 使用 `sheet, max, cursor` 返回同一结果。待结案返回 PENDING，作废返回 SUPERSEDED。令牌只能用于原批次，跨批返回 CONFLICT。分页固定于日切快照，后续营业流水不得挤进旧版。
- 返回 `batch, revision, total, entries, next`。按凭证过账顺序列出原票和撤销票，返回每笔已登记的修订号、业务号、类型、参与方、金额、原票号和全部分录。最后一页 `next` 为 null。`closingVoucher` 接收 `batch, ref`，返回 `{batch, entry}`，日切后登记的凭证视为 MISSING。

## 日切存档签章

- `closingCertificate` 接收 `batch`，返回 `document` 与 `seal`。document 含日切字段 batch、revision、total、fees、posted、reversed、accounts，以及冻结全部凭证 entries，格式同冻结凭证导出。未结案或作废返回 PENDING 或 SUPERSEDED。物料与凭证无法还原冻结余额或票数时返回 RECONCILE，不发签章。
- seal 是 document 的 ASCII JSON SHA-256，以 64 位小写十六进制表示。对象的所有键递归升序排列，非 ASCII 用 JSON 转义，分隔符只有逗号和冒号，无空格。`verifyCertificate` 接收 batch、revision、seal，修订不符返回 CONFLICT，签章值不同返回 `{ok:true, valid:false}`。后续营业账不影响已经发出的签章。

## 银行差异复核

- `bankReview` 接收 `batch, upload, review, revision, comment, dispositions`。每条处置包含 `account, result`，result 可为 ack（已核实）或 carry（下一班跟进）。旧 `legacyReviewBank` 使用 `sheet, tape, ticket, serial, notes, items`，每项 wallet、seal，seal 的 accept/watch 分别映射 ack/carry，忽略大小写。comment/notes 可省略，最长 600 个 Unicode 字符。
- 只允许已经以 exceptions 结案的银行单。待结案返回 PENDING；无差异或作废返回 NO_EXCEPTIONS；修订号不符返回 CONFLICT。处置名单必须覆盖差异中的每户且无额外账户，缺失或额外返回 COVERAGE，名单重复返回 INVALID。每份银行单只记一份复核；同号、同内容换序重放返回原回执，换号、改意见或改状态返回 CONFLICT。
- `bankReviewRead` 以 `batch, upload` 读取回执。回执包含 batch、upload、review、revision、comment、按账户排序的 dispositions 和 carried（保留到下班的行数）。复核不变更账户、凭证、差异和营业修订。
