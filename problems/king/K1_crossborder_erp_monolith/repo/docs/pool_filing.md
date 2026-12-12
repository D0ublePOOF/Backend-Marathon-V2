# 联办封卷交接规程

仓库、采购、银行和互助金共用这份交接规程。一个商户可以办几个基金，同一基金可以立几份卷宗。卷内各版按实际签收先后接续。补卷时可以改业务日期。

| 柜台业务 | 送办字段 |
|---|---|
| `pool-close` 封卷 | `tenant, fund, file, edition, previous, posting, base, day, members, cut` |
| `pool-copy` 重印 | `tenant, fund, file, edition` |

卷宗号、版号和收文号保留经办人所填原文。首版把 `previous` 填为 null，补卷填上一次签收的版号。`base` 填互助金当前收文位置，`day` 是记入基金的作业日。`members` 是签字人按受偿顺序提交的成员表，`cut` 是本次合卷报价的三处截止。各柜台沿用合卷成员表和基金手册的字段及取值范围。

**收件。** 换柜重送时，经办人先核对来件格式和本卷已经签收的原件。重送的基础收文位置可以变，其余签办内容都须与原件相符，包括成员顺序。同一版号收到另一份内容回 `409 pool_conflict`。新办须接在卷内最新一版之后，基金、各成员登记版与三本账也须对得上当前时点，过时回 `409 pool_stale`。再查指定的 `posting` 是否已由本基金收过，普通来单与其他卷已经用过的号都回 `409 pool_posting`，之后才核价、入账。格式有误回 `422 pool_invalid`。

**基金联。** 联办卷用最高未赔额列支，零额也入账。多箱合法金额合起来超过三十位时，系统照原数记。新签版换新的收文号，更正上一封的收文和作业日。基金里这笔扣款从头到尾使用首次收文号，其他单据照此办理退款。更正若让后面已办的退款找不到原扣款，或退得超过应扣额，基金回 `409 fund_history`。没办成的封卷、收文号和收文位置都可重新使用。

**随卷回执。** 两种业务均交付 `{fund,file,edition,previous,posting,known,day,quote,charge}`。`quote` 是本次联办的整份报价，`charge` 是刚收妥这份来件时、截至卷上作业日的原扣款整行，包含分摊和缺口。历史卷以当时交付的回执为准。查不到原卷回 `404 pool_missing`。

旧柜台交来的 `pool_archive(tenant,fund,file,edition,ordinal,posting,root_notice,request,receipt)` 与基金收文相连。`ordinal` 在卷内从 1 起编。`root_notice` 是原扣款号。`request` 的 JSON 保留 fund、file、edition、previous、posting、day、members、cut。`receipt` 的 JSON 是当时随卷交付的整件。
