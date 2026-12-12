# 订阅组检查点

captureCheckpoint(lane,group,mark,now) 对已登记组取得一次只读截面。now 取现有业务毫秒范围。返回 lane、group、mark、now、ordinal、last、floor 和 counts。ordinal 从 1 按本组首次封存顺序递增；last 为该组实际分配消息的最大 seq；floor 为从最早分配开始连续 acked 的最后一个 seq。没有此类消息时为 0。其他业务线、组及未匹配的消息序号形成的空档可以跳过，dead 仍阻塞 floor。counts 按 ready、leased、delayed、acked、dead 给出整数计数，空分类也是 0。

检查点按 lane、group、mark 留存。相同 now 重放返回首次回执；不同 now 返回 CONFLICT。readCheckpoint(lane,group,mark) 可在其他进程或重启后读取。未知组或卷号返回 MISSING。抓取观察到的租约在 now 等于 until 时失效，旧租约已领取三次则视为 dead，否则视为 ready。彩色投递的 due 尚未到时，ready 归 delayed。抓取、读页和比对都不领取、确认、回收或重投消息。

pageCheckpoint(lane,group,mark,after,limit,state) 返回 rows、next。rows 仅收录封存时已投给该组的消息，按 seq 升序。每项给出 seq、key、state、attempt、generation、owner、until、due；仅有效 leased 项保留 owner/until，其他项填 null；彩色队列保留当次的业务到期时刻 due，普通消息为 null。after 默认为 0，为非负 JSON 安全整数，取严格大于该值的 seq。limit 默认为 25，范围 1 到 80，必须是 JSON 整数。state 默认为 any，也可指定一种 counts 状态。仍有下一条匹配行时 next 为当前最后的 seq，否则为 null。

listCheckpoints(lane,group,after,limit) 以该组 ordinal 分页，返回 marks 和 next，游标和页大小规则同上。compareCheckpoints(lane,group,before,after) 接受两张卷号，返回 before、after、rows。后卷的 now 小于前卷返回 INVALID。按 seq 升序列出新增、消失或任一账面字段变化的项；每项给出 seq、before、after，缺的一侧为 null。两份时间相同的合法卷可以互比，重复读取始终按封存内容返回。

旧台 legacyCheckpoint(channel,station,ticket,time) 通过相同入口封存，legacyCheckpointPage(channel,station,ticket,since,rows,status) 读取相同数据。不同组可以同时使用同一卷号。非法时刻、筛选状态、页参数或空标识统一返回 INVALID。
