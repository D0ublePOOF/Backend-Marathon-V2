# 定期回滚调度

`request` 是调度单编号，`review` 是已签封的历史回滚对照单编号。每个租户有独立调度单，编号不与发布工单共享。`message` 是该调度单内一次领取、退回或执行的投递编号。项目名、编号和值班员名保留原始 Unicode。调用时可用下表中的三代别名。响应使用 v3 字段名。

| v3 | v1 | v2 |
| --- | --- | --- |
| `review` | `impact_ticket` | `review_id` |
| `message` | `envelope` | `delivery_id` |
| `owner` | `cashier` | `station_id` |
| `now` | `clock_ms` | `observed_at` |
| `duration` | `window_ms` | `lease_ms` |
| `due` | `fire_at` | `scheduled_at` |
| `lease` | `dispatch_mark` | `lease_mark` |
| `reason` | `handback_note` | `return_note` |

`due`、`now` 和 `duration` 是以毫秒为单位的非负十进制字符串，支持 0 到 9223372036854775807，无前导零。三代入口亦接受 JavaScript 安全整数范围内的 JSON 数字。响应的毫秒字段统一以十进制字符串返回；`epoch` 与代际返回整数。超出时间范围、租期不在 1 到 3600000 毫秒间、或租期终点溢出，返回 422 `invalid_schedule_time`。

- `scheduleOpen(tenant,request,review,stamp,due)` 在当前代对应对照来源时开单。已执行的对照拒绝新调度，返回 409 `review_executed`。验签失败返回 409 `impact_stamp_mismatch`，当前代与对照来源不符返回 409 `stale_generation`。返回 `{request,review,due,stamp}`；相同编号与参数始终返回开单回执，异参数返回 409 `request_conflict`。不同调度单可引用同一对照单。
- `scheduleClaim(tenant,request,message,owner,now,duration)` 在 `now >= due` 时可领取，首次成功分配 `epoch=1`。已存在未到期租约时拒绝所有新投递，包括同值班员，返回 409 `schedule_leased`。`now == deadline` 可由其他值班员直接抢占，先记录过期再分配下一个 `epoch`。返回 `{lease,epoch,deadline}`。过早领取、时钟早于最近租约事件、已结案分别返回 409 `schedule_not_due`、`schedule_clock_behind`、`schedule_complete`。
- `scheduleReturn(tenant,request,message,owner,now,lease,reason)` 在当前所属租约时间区间 `[领取时刻, deadline)` 内退回，保留原始备注。备注必须包含非空白内容，长度不超过 480 UTF-8 字节，非法返回 422 `invalid_return_reason`。返回 `{state:"waiting",epoch}`。退回释放租约，下一次成功领取仍递增代次。
- `scheduleCommit(tenant,request,message,owner,now,lease,expect)` 在同一租约时间区间执行锁定的历史回滚对照。签封、对照投影和当前代际仍用回滚对照接口的错误码。若对照已经由另一张单据或接口提交，返回 409 `review_executed`。提交发布计划、对照回执、调度回执与审计记录必须同事务，并返回首次恢复的计划。租约失效、不属于该值班员或者不符合区间，返回 409 `lease_stale`。当前原生重算结果与持久化的租约签封不一致，返回 503 `inconsistent_lease`。
- `scheduleSweep(tenant,now)` 释放租户下所有 `deadline <= now` 的租约，返回 `{expired:[request,...]}`，按截止时间及工单 UTF-8 字节排序。多站点并发巡检只能记录一次该租约的过期事件。其他状态和发布代保持不变。
- `scheduleView(tenant,request)` 返回 `{request,review,stamp,due,state,epoch,owner,deadline,lease,plan,events}`。未持有租约时 `owner`、`deadline`、`lease` 均为 null。`plan` 仅在已执行时为首次恢复的计划。`events` 按连续的 `revision`（从 1 开始）排序，记录 `{revision,type,observed,data}`。`open` 的 observed 为 null，data 为 `{review,due}`。其他事件的 observed 为时钟字符串，`claim` 的 data 含 `{epoch,owner,deadline}`，`return` 含 `{epoch,owner,reason}`，`expire` 含 `{epoch,owner}`，`commit` 含 `{epoch,owner,generation}`。

调度单不存在返回 404 `unknown_schedule`。领取、退回和执行的成功投递持久化回执可跨终端和重启。相同编号、操作及业务字段重投，即使状态已变化，也返回首次成功回执。重复编号但字段或操作不同返回 409 `delivery_conflict`。失败不记回执，不修改代次、计划或审计事件。

租约签封使用 FNV-1a 64 位，输出 16 位小写十六进制字符串。依序输入八个字段，每个字段前加 4 字节大端长度。字段为 UTF-8 编码的 `schedule-lease-v1`、租户号、调度单号、回滚对照签封、值班员号，再加 8 字节大端编码的代次、领取时刻、截止时刻。该签封用于回环服务间的数据一致性校验。

### 独立巡检

用 `python -m ops.patrol TENANT OWNER run` 启动本机定期巡检服务。数据库来自 `SERVICE_DB`，系统时钟使用 Unix 毫秒。`--lease-ms` 默认 3000，`--period-ms` 默认 1000，允许 1 到 3600000。新周期从第一次抢占的时刻冻结截止线，多个进程可共用项目与数据库。已有巡检租约时，到期前其他进程和同名进程均不得领取新租约。巡检进程可用 `claim --now TIME`、`finish --now TIME --epoch NUM` 单步推进周期。输出为逐行 JSON。单步业务失败输出 `{error}` 且退出码 1。

- `claim` 返回 `{epoch,cutoff,expires}`。到期时接班进程递增代次并沿用上一持有人的冻结截止线。周期尚未到期返回 `patrol_not_due`，已有有效巡检租约返回 `patrol_busy`。当前周期合法完成后，下一周期才从新的领取时刻确定截止线。
- `finish` 校验巡检人、代次及其领取时刻到租约截止的左闭右开区间，随后按冻结截止线释放调度单。结果 `{epoch,cutoff,next_due,expired}`、租约释放和审计均在一次事务内，下一期是本次完成时刻加 `--period-ms`。当下一周期超出有符号 64 位时间上限时，`next_due` 为 null。相同巡检人、代次、完成时刻和周期参数可重新读取第一次完成结果；其他陈旧执行请求返回 `patrol_stale` 且不写入。巡检只回收租约，手工 `scheduleSweep` 仍可调用。
- `schedulePatrol(tenant)` 返回 `{epoch,owner,next_due,cutoff,expires,last}`，没有正在执行的巡检时 `owner`、`cutoff` 和 `expires` 为 null。`last` 为上一成功周期的结果，尚未完成过周期时为 null。找不到记录返回 404 `unknown_patrol`。巡检只接受已开户项目，编号原文不修改。

### 原生计算进程恢复

历史对照和调度命令依赖同一站点的计算进程。计算进程退出、通信断开或停止接收和返回计算帧时，正在执行的命令在 3 秒内返回 503 `engine_unavailable`，本次数据库写入全部回滚。下一条依赖计算的命令应能重启本地计算进程，调用方可用原投递号重试。两站共享的数据和非计算接口在恢复期间继续可读。原生协议正常返回的输入错误保持 422。
