# 订阅台本地接入

启动 `node gateway/main.js spool.sqlite`，标准输入和标准输出均为 UTF-8 JSON Lines。一个 `lane` 是独立业务线，同一磁盘队列可供多实例使用。各实例按输入顺序处理，独立实例可以并发。返回 `ok` 与结果，拒绝时返回 `{ok:false,code:…}`。

- `subscribe(lane,group,pattern)` 注册订阅，以点号分层。字面标签为英文、数字、下划线、连字符。星号代表恰好一层，末尾井号可覆盖零至多层，同组多个模式匹配只生成一个副本。新增订阅只作用于之后发布的消息。同业务线重复注册同一规则幂等。
- `publish(lane,key,topic,body)` 返回 `seq`。相同业务线和 key 的重投必须具有同一主题与相同 JSON 内容，返回原序号。对象字段顺序与身份无关，数组保持顺序，数值输入限 JSON 安全整数，字段名与字符串需为完整 Unicode 字符。内容冲突返回 CONFLICT。旧 `legacySend(channel,ticket,subject,document)` 是相同格式的渠道适配。
- `claim(lane,group,owner,now,lease)` 的 `now` 是非负业务毫秒，`lease` 为 1 到 3600000 毫秒。返回 `item`，有可领取投递时含 key、topic、body、token、until、attempt，无货返回 null。按发布时间选择最早的可领取项；持有中的租约不阻挡后续项。
- `ack` 和 `nack` 均接受 lane、group、key、owner、token、now。租约用左闭右开区间，到期即作废。同一次成功 ack 的原回执可重试。旧回执或不匹配的回执返回 STALE。同一消费者再次领取也属于新的租约。
- 每组每条消息每代最多领取三次。未达上限的 nack 立即使其可领取，第三次 nack 进入 dead；第三次超时在下一次 claim 时归入 dead。仅 dead 可通过 `redrive(lane,group,key)` 开启下一代，恢复三个领取机会。其他状态返回 STATE。
- `inspect(lane,group,key)` 返回 `state,attempt,generation`，没有此投递时返回 MISSING。`report(lane,name)` 查询业务线的运营报表，如 depth、dead_register、redriven 和 patterns。
- `settleBatch(lane,group,batch,owner,now,entries)` 一次提交 1 到 30 条现有租约的回执。每条含 `key,token,op`，`op` 为 `ack` 或 `nack`，同批 key 唯一。某条拒绝时返回它的错误码，之前的回执回滚且本批号可重新提交。全批成功返回 `batch,items`，`items` 是按 Unicode 码点排序的已处理 key。相同业务线、组和批次号下，变更司机、时刻或任一条内容返回 CONFLICT，条目的排列顺序不影响重放。
- `shiftReturn(channel,station,ticket,driver,time,entries)` 与 `settleBatch` 共用幂等作用域。传给旧交班台的条目包含 `column,receipt,result`，对应 `key,token,op`，`result` 用 `ok` 表示 ack、`hold` 表示 nack。回执是不透明字段，可能含斜线及其他分隔符，应按领取结果的原字符串传递。
- `sweepPlan(lane,group,now)` 按发布时间列出截至 `now` 已到期且仍处于 leased 的前 30 项，各项含 `key,token,generation,attempt,until`。`sweepCommit(lane,group,now,entries)` 接收 1 到 30 条这类观察值。只在到期毫秒、回执、代次和领取次数仍与观察一致时改变投递，没到期、已被确认或重新领取的投递跳过；清理按领取次数转 ready 或 dead，返回实际处理的 key（按提交顺序）。

## 分级车道和调度回执

同一业务线可并行投递普通消息和红、黄、绿分级消息。现有订阅匹配两者，投递按消费者组独立。普通领取和巡检只处理普通消息，直接用普通 ack、nack、redrive 处理分级消息返回 CLASSIFIED。

- `priorityPublish(lane,key,topic,body,color,release)` 的 `color` 为 `red`、`amber` 或 `green`，`release` 为业务毫秒整数。旧终端 `priorityTape(channel,ticket,subject,document,flag,notBefore)` 映射 R/红、Y/黄、G/绿，`notBefore` 为 1 至 13 位十进制毫秒数字串，允许前导零。与普通发布共享业务号，重放要满足相同类型、主题、内容、颜色和时间；有任一差异返回 CONFLICT。订阅在新消息发布前才参与投递。
- `priorityPolicy(lane,group)` 读调度表，默认 `{edition:0,schedule:["red","red","amber","green"]}`。`priorityConfigure(lane,group,edition,schedule)` 输入 3 至 9 项颜色，必须覆盖三种颜色，允许重复为该级别增加轮次。不同方案只在输入当前版次时保存、版本加一并从第一个轮次重新走，旧版返回 POLICY_MOVED。相同方案用当前或前一版次重投返回当前记录，游标不重置。
- `priorityClaim(lane,group,worker,now,lease,count)` 最多 12 项，`now`/`lease` 与普通领取相同。每次从该组持久化游标出发，按调度表循环寻找最先有可领消息的颜色，同一颜色按发布顺序。选择后下一次从该颜色轮次的后继开始；游标按业务线和组隔离，无可领消息时不移动。只能领 `due <= now` 的就绪或已在 `now` 到期的消息。首次 `due` 等于发布时间门槛。返回 `items`，每项有 `{key,topic,body,color,receipt,until,attempt,generation}`。同一回执只属于一个投递、代次及领取，租约到 `until` 即失效。最多领取三次；第三次到期在下一次分级领取时归入死信。
- `prioritySettle(lane,group,key,worker,receipt,now,result,delay)` 的 `result` 可为 `delivered` 或 `retry`。`delivered` 可省略 `delay` 或使用 0，完成投递。`retry` 需指定 0 至 3600000 毫秒，前两次按 `now + delay` 再开放，第三次转入死信。返回 `{state,due}`，dead/done 保留之前的 `due`。回执错误、已过期且未完成或操作员不匹配返回 STALE。成功的原操作可重放，不改变时刻或状态；同一当前代的有效回执变更结果或延迟返回 CONFLICT。
- `priorityInspect(lane,group,key)` 返回 `{state,color,due,attempt,generation}`。`priorityRedrive(lane,group,key,now,generation)` 只重投该组当前代的死信，将代次加一、领取次数清零、`due` 设为 `now`。旧代回执和重投命令均返回 STALE；同代的非死信重投返回 STATE。

### 司机换班与租约续期

每次新领取的控制版次 `version` 为 0，移交不增加领取次数或代次。`priorityLeaseInfo(lane,group,key)` 返回 `{state,worker,until,generation,attempt,version,offer}`，`offer` 为空或 `{recipient,deadline}`。

参与移交或续租的操作都接受 `{lane,group,key,worker,receipt,now,version,operation}`。`operation` 在同业务线和组内唯一。完全一致的报文重放读取首次成交结果，允许跨进程或进程重启；变更字段返回 CONFLICT。仅有效、当前控制版次和当前回执可操作；普通操作还必须匹配当前司机。超时、旧版次、旧回执和错误司机返回 STALE；`now` 不能早于本次成功领取或之后的任一成功移交操作。幂等重放仍返回首次结果。失败不产生审计或操作回执。成功结果包含 `key,receipt,until,generation,attempt,version`。

- `priorityRenew` 加 `lease`，续租后到期时刻为 `now + lease`，必须大于原截止，窗口无效返回 WINDOW。成功轮换回执并取消现有邀约。老终端 `priorityRenewTape` 接收 `{channel,station,package,driver,voucher,time,serial,ticket,window}`，其中 `time`、`serial`、`window` 为 1 至 16 位十进制数字串，支持前导零；旧接口与新接口使用同一 `operation` 和同一个回执。
- `priorityOffer` 加 `recipient,window`，由当前司机发起邀约，`deadline = now + window` 必须不晚于租约到期，不能邀请自己，窗口无效返回 WINDOW。已有邀约可被当前司机替换。同一接收人的邀约未到期时，新操作必须延长邀约窗口，否则返回 WINDOW；成功递增 `version`，附加 `offer` 对象，原回执有效直到司机真正移交或续租。
- `priorityCancelOffer` 由当前司机撤回邀约，附加 `offer:null`。不存在当前版次的邀约返回 OFFER。
- `priorityAccept` 加 `lease`，只有邀约的指定接收司机可在邀约到期以前接受；无人邀请、邀请已过期或接收方不匹配返回 OFFER。成功时到期为原截止与 `now + lease` 的较晚值，轮换回执、清除邀约并更换司机。上一班司机的回执随即失效。主动续租、换班或重新领取都会使之前的邀请失效。
- `priorityAudit(lane,group,after,count,key?)` 返回成功续租与邀约变更后的持久化记录。按事件号递增，`after` 排除该编号及以前记录，首读用 0；`count` 为 1 至 32；可指定 `key`。返回 `{rows,next}`，下一页仍使用 `after=next`，没有下一页时 `next` 为 null。每行含 `{event,key,generation,attempt,kind,worker,now,detail}`，成功续租、邀约、移交及撤回的 kind 分别为 renewed、offered、transferred、withdrawn。续租记录的 `detail.additionalMillis` 是追加窗口的毫秒数，撤回记录的 `detail.previousOfferDeadline` 是被撤回的原定截止时刻。相同回执重放不新增审计。

### 班次容量与投递日志

- `priorityGate(lane,group)` 读取 `{edition,limits}`，默认版次 0，各颜色上限 100000。`prioritySetGate(lane,group,edition,limits)` 修改 `{red,amber,green}` 的活跃租约上限，每项为 0 至 100000。只允许从当前版次更新，并递增版次；按当前版或前一版重投当前方案返回当前记录，其他旧版返回 POLICY_MOVED。降低上限不夺回已交付的租约，只阻止超额的新领取。
- `priorityLoad(lane,group,now)` 返回 `{edition,colors}`，每个颜色列出 `{waiting,delayed,active,limit,slots}`。`active` 只统计未到期且仍租出的项；`waiting` 是已开放的候选项，`delayed` 是尚未开放的项目，两者都排除达到三次领取上限的投递。容量不影响 waiting/delayed 统计。`slots` 取 `max(0,limit-active)`。发起多领时随每次领取递减可用容量，轮转遇到无空位的颜色时跳过。保持不同业务线与订阅组隔离。
- `priorityEvents(lane,group,after,count,key?)` 以事件号分页读取投递状态更新，分页协议与 `priorityAudit` 相同。每项为 `{event,key,generation,attempt,kind,worker,now,due}`。成功领取对应 claimed，挂起重试对应 deferred，签收为 settled，达到上限并明确拒绝为 dead，达到上限并由领单巡检发现到期为 expired，重投为 redriven。重投事件归新一代和第 0 次领取，操作员为 null。异步清理与重投的日志必须与其状态修改原子可见，同一回执重复确认不增加事件。

### 纸质批量交班单

`priorityShiftBatch(lane,group,worker,now,operation,entries)` 一次提交 1 至 12 个不同消息。每条为 `{key,receipt,version,action,...}`，`action` 对应 renew、offer、accept、cancel，按上面的单项接口补充 `lease` 或 `recipient,window`。签发人、业务线、组、时间和操作号由表头统一确定，行内同名字段不使用。非法数量、重复消息或未知动作返回 INVALID。任一项不符合业务条件时返回其拒绝码，所有明细、回执和审计都回滚。成功返回 `{operation,items}`，`items` 按首次提交顺序；同操作号跨进程重投相同内容时可以调换行序，返回首次回执。与单项操作共享操作号，任何内容发生变化返回 CONFLICT。批量产生的明细审计 `detail` 包含 `sheet`，值为操作号。
