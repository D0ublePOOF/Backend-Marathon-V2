# 银行跨簿改挂凭证

一笔到账本来销在左簿，现在要挪一部分给同一客户的另一份已签托收簿。改挂单带着原收款号、左右两张联票和一张双方签字的去向表。银行先找出原款还可以从哪些票上退，再看右簿这些组今天如何收款，以及左右两边的金额能否按签字的去向逐分对上。改挂不调整营业发票和营业柜台的版本号。

## 柜台联票

下面是通过 POST /clearing/v3/move 送来的一张改挂单。

    {"tenant":"东区","transfer":"改-18","fromBook":"春","toBook":"夏",
     "parent":"汇-1","debit":"退-18","credit":"收-18","day":"2026-03-12","amount":"8",
     "routes":[{"from":"北","to":"甲","cap":"*"},{"from":"北","to":"乙","cap":"3"},
               {"from":"南","to":"甲","cap":"5"}]}

fromBook 与 toBook 必须是不同簿。原簿上按 parent 的剩余实销来源退回，手续和普通退票一致。目标簿按去向表中所有不同的 to 组收款，各档次、权重、满额和余分沿用原簿约定。每条 routes 指定左簿来源组、右簿目标组以及本次能沿这条路线改挂多少分。cap 是正整数分文本或 "*"（不限本条），每一对组只签一次。只允许在这张表内找去向；某组既可以拆给几组，也可以接好几组的钱。左右两联按各自簿规算出的每组金额都须原数配平。存在多种可行去向时任一种都可受理，票据不印柜员选择的内部拆款路径。

例如左簿可退甲 4 分、乙 4 分，右簿分别应收丙 4 分、丁 4 分。签了甲到丙、甲到丁、乙到丙三条不限额路线，可以办全额。乙只有丙可以收这 4 分。若把乙到丙的上限改为 3 分，两簿各自合计仍是 8 分，联票却办不成。

单号、簿名、组名沿用托收簿原文。金额与有限 cap 都是 1–30 位正整分字符串，无前导零。day 为真实 YYYY-MM-DD。去向表 1–900 行、同对组不得重复。输入格式错误或两端是同一簿退 422 clearing_packet。版本或操作不存在退 404 operation。v1 的顶层可把 tenant、transfer、fromBook、toBook、amount 写作 account、slip、left、right、minor；v2 对应 namespace、voucher、origin、destination、paid。各版均接受正式字段，在同一张单重复给一对同义字段退 422。字段所载的号码和零头不做数值转码。

## 受理、退单和号簿

成功返回 201 和 {transfer,debit,credit}。debit、credit 各自都是完整的普通托收簿流水回执，含 book、ticket、serial、day、allocation，分配行和符号照各自簿规打印。两联分别取得本簿的下一个收件序号。两张原件和一张改挂凭证同收同退，任何一端受理不了都不占号。即使内容相同，先前单独签过的本地联票也不能改作本次改挂的一联。两簿不同，左右联允许使用相同的本地票号。

找不到已签簿退 404 clearing_book。不是签条上的组、或两簿逐组金额无法按去向表对平，退 409 clearing_route。左联非原收款、早于原收款或可退不足，退 409 clearing_source。右联准入组无法收足，退 409 clearing_target。一联票号已被其他业务占用退 409 clearing_leg。已收过的同一客户改挂号，改条款退 409 clearing_conflict，原意图重送优先返回 200 和首签回执，去向表行序无关。

改挂和普通收退都可能晚到。按业务日和各簿收件序号复算时，较晚业务日的逐票分配允许变化。若会使后来的普通流水无法兑现，改挂退 409 clearing_history；普通单本来的此类退单沿用 trust_history。若使另一张已受理改挂的两联不再符合那张票的组间去向或上限，本次普通单或改挂单均退 409 clearing_history。重新核对涉及本簿的每一张已签改挂，另一联可能属于第三本簿。已经印出的原始凭证在允许重算时仍保留首签原文。

## 按原票重印与往日核账

POST /clearing/v3/copy 交 tenant、transfer，返回 200 和首次受理的完整双联凭证。未知号退 404 clearing_ticket。两张普通局部票也能从 /trust 对应簿的 copy 重印，其他柜台或重启后一样。

POST /clearing/v3/trace 交 tenant、transfer、day，可另给独立的 fromCut、toCut。两项都是非负安全整数，省略各取本簿最新序号。返回 {transfer,day,fromCut,toCut,debit,credit}。每一联只选本簿在 day（含）之前且收件序号不超过本端 cut 的流水，从头按普通簿规核算。已看到该联就打印此时重算的 allocation 数组，未看到为 null，即使另一端已经可见。超前 cut 退 409 clearing_cut。该视图可与 /trust 的 view、bridge 逐行核对。旧银行只有 trust_book、trust_pledge 和 trust_events 的备份也能接着办理首张改挂。
