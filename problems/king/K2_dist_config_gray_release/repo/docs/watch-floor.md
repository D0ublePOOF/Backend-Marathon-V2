# 两台柜机共用的观察席

每次发布带一张现场观察单。柜台受理 watchNotice（收减席通知）、watchPreview（排班）、watchSeal（签原单）、watchTransfer（交接调席）、watchPrint（取副本）。三代入口均为 POST /v1、/v2、/v3 加操作名，顶层 tenant、request、expect 沿用原版本别名。业务号按原字节区分。手持机按现场资料中的窗口顺序写表，重发时允许调换名单的行序。

排班和签单都交 packet，内含 generation（发布代数）、cut（收到的第几份减席通知）、rooms、visits。各席室以 room 命名，slots 是每天各班连续可用的席数。一个班以 0 开始，最后的边界为 slots 的长度。场地有 1–12 间、1–24 班，每间每班 0–8 席。每张单最多有 18 个观察任务。每项含 ticket、subject、lane、priority（0–99，小号先）、from、until、choices（可去的席室）；可另写 line，同组人员须在同一间交接。各文本号非空、保留空格和原 Unicode；行内不接受同一席室两次。所有房间班数相同。进场占用 from 至 until 前整段的一个座位，中间不得换房。

lane 为 candidate、stable 或 all，按单上指定发布代、该代的盐和真实分流引擎决定观察人当时在哪边。已全量晋级后没有候选。未入选的人不占位，也不约束同组。排班须让所有入选任务同时有座位。以优先顺序逐张读最终的房号（同优先按票号 UTF-8 字节），取可兑现的最小整串；房号也用 UTF-8 字节顺序。无解时从排班顺序的末尾向前逐张试撤，只要撤后仍无解就去掉该张。报单上留下能说明冲突的票号，次序同排班。不会签部分座位。

减席通知交 note（同一事故号）、room、from、until、loss 和 expect（该事故上一次的修订，首次 0）。每份成功通知占用本租户下一个收件序号，改报整份替换旧报；loss 为 0 表示解除。同一房班的不同事故损失相加，余席最低为零；只使用 cut 以内已收的各事故最后一版。通知可跨过单末，在表内只算相交班。打印旧单使用签下时的排班。各个单号代表独立演练，不向别单占座。

通知返回 {note,revision,cut}。预排返回 {generation,cut,assigned,free,blocked}。assigned 按排班顺序列 {ticket,room}，free 按 room 返回各班剩余席数。无解时 assigned 为空，free 为减席后、排班前的底数；可排时 blocked 为空。签单另交 book，成功在上述结果加 book、edition（首次为 1）。无解退 409 watch_blocked，单号可重用。用同号再次签原单，语义相同返回首次回执（房间、任务、可选席室的输入顺序都无关），异文退 409 watch_conflict。

调席交 book、request、expect（现行单版）、moves，每行是 ticket 和 room。按整组换完后的座位数和同组约束复核，未点名的签席保持原位；同一请求不重复占座。空组、重票、不存在的任务或不在可选席室、容量或同组有冲突均退 409 watch_moves，不留版、不占请求号。成功返回下一版完整单。已受理的同号同组重送，先取首次回执，忽略此次 expect；换内容退 409 watch_conflict。空转但有效的交接也要登记。watchPrint 交 book，可给 edition，缺省查最新。未知版本或单号退 404 watch_book，未知发布代按旧柜台约定，超前收件序号退 409 watch_cut，过期修订退 409 watch_stale。其余报文错误退 422 watch_packet。所有成功业务应答均为 HTTP 200。

应急柜另有 watchRelief，交 book、cut，可给 edition 和 pinned（不得移动的票号数组，属于所选版，不重复，默认空）。按原签的发布代、人员和场地，套用新收件界限重排。依次取搬动人数最少、这些人总占班数最少、完整房号序列最小的可行排法。原位取所选版，省 edition 取最新。返回同版完整单，cut 和余席按新界限，另加 moved（搬动票号按排班顺序）。无解时保留固定席限制，按退单规程求冲突票，moved 为空。演练不产生新版。

旧现场库按 sql/schema/09_watch.sql 可交换。watch_original.packet 存签单的规范 JSON，rooms 是房号到席数数组的对象，visits 按优先级和票号排序，from、until 在盘上叫 start、end，choices 已排序，缺省 line 存 null。selected 是当年的入选 visits，capacity 为当年的减席后底数。watch_edition.sheet 按接口原样存，watch_exchange.moves 存票号到新席室的对象，sheet 是该次回执。旧库可交来继续营业。单上 from 和 until 必须为整数且在房间班数范围内；通知的班边界为 0 至 2147483647，loss 为 0–8，每个窗口均左闭右开。

小队还有 watchPassage 的实际搬席单。交 book、edition（起版）和 target（到版），在原签底数上一个单位接一个单位搬，所有中间状态都须容纳全班。每个 line 整组一次换房，独立票一次搬一人，只能进原签允许的房间。最多 6 张入选观察票、4 间房，超规模退 422 watch_route。给出搬次最少的路线；等长时从第一步起逐项比，按单位在排班表首次出现的顺序、再按目的房号取先者。返回 {book,source,target,possible,distance,steps}，每步 {tickets,room}，组内仍按班序。堵住时 possible 为 false、distance 为 null、steps 为空；同版可达且距离为零。演练不会签新单。
