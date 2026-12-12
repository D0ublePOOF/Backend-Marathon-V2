# 接班调度员的分片交割簿

原队列照常收发、续租、签收、重投和封存组盘点。接班调度表根据一份已封的组盘点，在可接班的工位中分配分片；工位按表释放、接管、签交。分片交割不提前签收消息，也不缩短原有投递租约。已归档的纸带可单独办交班。

所有命令复用 JSONL 网关。成功回单含 ok:true，失败沿用 ok:false、code。每份材料以 lane、group 和自己的编号为范围；各标识为 1–80 个 Unicode 字符。时间、序号、代次、次数均为非负 JSON 安全整数；序号从 1 起。以下列表按 Unicode 码点排序。登记同号同业务内容可重放，更改内容报 CONFLICT，未找到凭据报 MISSING，坏单报 INVALID。

接班前可直接登记班组名册和外站盘点。表单校验、按组存档、旧机读纸带和纸票换新票的入口已接好。调度台可以直接取这些归档材料编排首班，调度过程中再去和现场已封盘点对接。

### 班组、盘点与分片

boardRoster 登记 roster 和 members。每个工位有 id、rack（机架）、slots（可同时照管 0–16 个分片）、tags（可接的标签）。工位 id 唯一，标签集内不可重复。返回 lane、group、roster、members。工位及其标签排序后保管。

boardTape 登记 tape、now、rows。每行沿用盘点投递的 seq、key、state、attempt、generation、owner、until、due。序号和 key 各自唯一。合法 state 有 ready、leased、delayed、dead、acked；只有仍有效的 leased 行带 owner 和严格晚于 now 的 until，其他行两栏为 null；due 为 null 或业务时刻。delayed 必有晚于 now 的 due。回单 lane、group、tape、now、rows 按序号排列。

boardPlan 登记 plan、parent（首班为 null）、roster、source 和 shards。source 在 {mark:组盘点号} 与 {tape:纸带号} 中选择。每个分片有 id、tag、copies（1 或 2）、keys。分片 id 不重复，所有分片的 key 不能重复，必须属于本卷。全部未签收行都要被覆盖，已签收行可留在分片或不填。缺失、重复认领或写了卷外 key 报 COVERAGE。没有待办的分片无须派人。未签收的 dead 仍须有人接班。每片 floor 是该片从头连续签收的最后一条 seq，没有为 0；work 是未签收行数。

先尽量安排最多的工位席次。同一分片只能派标签相符且不同机架的工位，一个工位不能超 slots。席次一样多时，让上班已经签交的原工位尽量留在同片。再遇平局，按分片 id 逐片比较排序后的工位名单，缺位排在所有真实工位之后，字典序靠前的方案采用。缺工位允许出班表。回单为 lane、group、plan、parent、now、placements、filled、retained。placements 按分片排序，每条 shard、members、missing、floor、work。

续班须以上一份已签交的同组计划为 parent，否则报 PENDING。新卷时刻不得回退，已有 seq 不应消失、换 key 或代次倒退。同代内领取次数不能减少，已签收不能回到未签收；新插入的 seq 必须晚于旧卷尾。旧纸带与现场盘点按同样的历史关系交接，不符报 HISTORY。未完成不占 plan。分片可以在续班调整，上一班仍持有但本期撤下的分片也要办释放。

### 释放、接管和签交

boardRead 输入 plan，回单是本期班表。boardState 输入 plan，回 lane、group、plan、version、now、sealed、owners。初始 version=0，now 取本期盘点时刻，owners 从父卷的最终持有关系承接，首期为空。owners 按 shard、member 排序，每行 shard、member。

boardStep 输入 plan、ticket、base、now、actions。每行 shard、member、op（release 或 take）。一批至少一行；同片同人重复填报 INVALID。先按 shard、member 排序办全部 release，再按相同次序办 take。release 只能释放本班仍持有且不在目标安排的组合；take 必须是新安排、尚未持有，片上上班不再安排的持有人已经全部退出。正在使用的旧投递租约独立有效，若还有不在本期该片安排的领件人，接管要等它到期。业务时钟到达 until 即不再阻挡。上述交接不合格报 FENCE。批内后行失败整批回退，票号和版本均可沿用。base 不符报 STALE，时间倒退报 CLOCK。成功每票推进一次版次并保管 now；相同票据归一后重放直接还首次 state 回单。票号绑定 plan、base、now 和规范化动作。已签交的计划不再接受新动作，报 SEALED。

boardSeal 输入 plan、base。未与目标持有完全对齐报 PENDING，base 不符报 STALE，成功只标 sealed、版本加一并永久记录签前 base。相同 base 的重印返回首次签好状态。boardLog 输入 plan、after（缺省 0）、limit（缺省 25，1–50）。按版本提供首次成功的操作与签交，每行 version、ticket、now、actions、sealed；签交 ticket 为 null，actions 为空。回 rows、next，有下一页时 next 是本页末行版次。

旧线台 legacyBoardStep 的 channel、station、sheet、bill、serial、tick、items 对应 lane、group、plan、ticket、base、now、actions。serial、tick 为非负十进制字符串，支持前导零，须在安全整数范围内。items 每条 partition、desk、mark 映射 shard、member、op；OUT 为释放，IN 为接管。票据等价时可以跨终端重印。

### 夜班备岗演练

boardDrill 收 plan、absent（缺省空工位名单）、locks（缺省空，每项 shard、member）。已离岗的人不能使用，所有指定组合必须同时满足标签、机架、席位、片上待办和副本数量，做不到报 IMPOSSIBLE，缺岗名单有陌生工位报 MISSING。按同一班表的原始来源、原父班和原有优先级重排其余人，独立于当前已办交接。回 lane、group、plan、placements、filled、retained、uncovered（比原班少派几个席次）、changes（只列有人选变化的 shard、lost、gained，均排序）。boardCandidates 收 plan、shard，分别试把每个工位定在这片，只列可办的组合。回 lane、group、plan、shard、candidates，每行 member、uncovered、retained。演练不占票号、不改持有、不留正式操作日志。

### 外站原始纸带

原线台可直接投递 legacyBoardTape，正常 JSONL 入口读取单据。docs/yard-strip-example.jsonl 是东库留的整张原带，可以原样送到网关。station、channel、roll 对应 group、lane、tape，edition 为 yard-v1。表头 at 为盘点时刻，base 为首卡以前的序号底数，tail 为全部跳号累加后的末序（空带等于 base）。全带共用 operators 字典，不可重复。

每张卡有八栏，顺序和各状态字母保存在 gateway/relief/forms/yard-strip-v1.json。jump 是正的序号增量；try、wave 是当次领取次数与代次；operator 从 1 编到人名字典末尾，0 表示无人。lease 与 wake 接受相对表头时刻的带正负号的毫秒数字串，~ 表示无值。其他数栏为非负十进制字符，可补前导零，绝对时刻和序号均不得超过安全整数范围。校验尾序、全卡栏位和字典后，按同一 boardTape 的规则存档。换到新版行格式应当能取得同一回单，然后照常办理分片计划与租约交接。
