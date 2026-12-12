# 编辑部拼版台交接册

总编把几篇不同版次的文稿拼成一期。校对员换班只拿成品、拼版单与来源凭条，仍要能查一处文字从哪里来、原稿同一处在本期用了几次。编辑随后改稿或维修索引不影响已付印的一期。HTTP JSON 与现有文稿服务共用数据库；下面的路径放在 /press 下。

### 编号、坐标与回执

所有编号、票号为 1–96 个 Unicode 字符。正文与印字区分大小写，保留原字符，拒绝孤立代理码元。坐标单位可填 scalar（码点，默认）、utf16 或 byte（UTF-8）。所有区间都是左闭右开，不能从一个字符中间切开。新工单返回 201，原样重放与查询返回 200；编号占用或业务不成立返回 409，不能读到材料返回 404，表单或坐标错误返回 422。错误 JSON 为 {error:记号}。同名工单重投按业务内容认定，忽略对象键序。编号按 Unicode 码点排序。

拼版台内已有坐标读尺 gateway/editorial/contract.js。interval 接受逐码点字符、起点、终点和本次坐标单位，返回两端的码点位置。join 的读尺对象是这一次被引用的子版块成品。转去回查出处时，才回到原稿的坐标。

### 来稿存档与拼版单

POST /tapes 接受 {tape,rows}。行含 doc、正整数 rev、body 和布尔 retired。每个 (doc,rev) 在带中一行，换序重投等价。回单原样列出这些字段，先按 doc，再按 rev 排序。不同带可独立入库。

POST /editions 办理 {issue,root,nodes}；nodes 顺序任意，每个有唯一 id。正式根和全部报来的版块都必须可编印。四种版块如下。

| type | 版块存根 |
|---|---|
| ink | text 是付印的版式字，如栏间符号。 |
| cut | source 标记 doc、rev，可选 tape；不填 tape 时从文稿历史拿指定版。unit、begin、end 表示摘录范围，空范围有效。 |
| quote | source 同上，exact 要取的非空原文，prefix 和 suffix 是紧贴两端的已知文字（默认空）。找出所有满足上下文的出现位置，允许相互重叠。无候选报 404 quote，无唯一候选报 409 ambiguous。 |
| join | parts 是有序数组，每项 use 指另一个版块。可选 begin、end、unit 在已经拼成的该块上裁切，缺省取全部。可以多次引用同一个块。 |

撤稿报 409 retired。缺失来源或版块分别报 404 revision、404 part。版块引用成环报 409 cycle。相同 doc 和 rev 是同一份历史凭据；一张拼版单见到的两份同号来源即使来自不同纸带，也必须能核对完整原文及撤稿状态，否则报 409 witness。整份工单退回可沿用同号。已成卷的 issue 改单报 409 conflict。回单 {issue,root,body,scalars,bytes,runs}，runs 是连续来源段数；同篇同版并且原稿码点紧接的段能合并，版式字只与相邻版式字合并。GET /editions/{issue} 读取原回单。

### 来源回查

POST /editions/{issue}/map 接受 {begin,end,unit}。返回 {issue,rows}。每行 out 为成品码点 [begin,end]，source 对版式字为 null，对引文为 {doc,rev,range,bytes}，原稿码点和字节范围各自成对。只取指定成品窗口，与段相交处裁短。空区间返回空行。
POST /editions/{issue}/where 接受 {doc,rev,begin,end,unit}。在原版指定非空区间，返回 {issue,ranges}，按付印次序列出完整连续使用这段原文的所有成品码点范围；只用了其中一截的不列。版号在这期从未使用报 404 revision。

### 校样改签

POST /editions/{issue}/corrections 接受 {ticket,edits}。每项 begin、end、unit 在本期成品中圈一段非空文字，was 必须等于圈出的原文，replacement 是要印的新字，允许空。单票至少一项。圈过版式字或跨不相连的原稿，报 409 seam。旧文对不上报 409 stale。按原文归并，同一原稿区间改成同样内容只记一笔；彼此相交且不完全相同、或同位置改出两个版本，报 409 overlap。新旧终端重投的 edits 排序或单位不同，落到同样的原稿改签可重放。

改签需要贯穿这期里原段的所有副本。只印了受影响原段的一截且没有印完整段的那次引用，须在退单注明 409 clipped，不能漏改半个字组。回单 {issue,ticket,body,patches}；每个 patch 含 doc、rev、begin、end、was、replacement、copies，坐标均为码点，copies 是各次使用在原成品中的区间。patches 按原稿 doc、rev、begin 排序。GET /editions/{issue}/corrections/{ticket} 可重印。原始成品、原稿历史和检索按原样保管。并发同号只存一份，失败不占号。
