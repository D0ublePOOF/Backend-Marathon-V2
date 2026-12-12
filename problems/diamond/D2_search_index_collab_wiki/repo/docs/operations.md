# 归档复核

交接磁带由旧终端导出，tools/tape.js 依顺序提交。每台客户端以自己的范围单位重放。tools/report.js 接收数据库文件和 reports 内的一份报表名，在关班时生成只读 JSON。

运维升级索引子进程时可通过 `WIKI_INDEXER` 指向本机可执行文件，留空则使用随仓库源代码构建的版本。该程序须支持文稿交接所需的两种坐标。出现不可执行或输出错误时保留上一版已发布索引，工作单保持可重试。

## 多文稿索引维修

维修作业处理已经写入的版次，只修检索投影和维修回执。服务断电后，值班员可用其他实例继续同一批次。单文稿和批量入口可同时使用，票号作用域互相独立。

- `POST /repair/plan/{desk}` 接收 `{ticket, rows}`。每项按该终端格式使用文稿和版次字段，1 至 100 条，文稿不得重复。票号最多 128 个 UTF-16 码元，文稿及操作员最多 160 个，均要求有效 Unicode。首次返回 201。同批次文稿和版次集合相同时返回 200，原终端的坐标类型和行序保留。集合发生变化返回 409 `batch`，不存在任一版次返回 404 `revision`，无任何记录。请求非法时返回 422 `packet`，未知终端返回 404 `desk`。
- `GET /repair/{ticket}?offset=0&limit=10` 查询进展。总计和行状态按同一数据库快照读取。按首次接收的顺序分页，`offset` 从 0 开始（最大 100），`limit` 取值 1 至 30，`next` 是下页 `offset` 或 null。返回 `{ticket,coordinates,total,counts,rows,next}`，`counts` 包含 queued、leased、published、superseded 各状态数量，`rows` 含 `{doc,rev,state,attempt,until}`。未领取的 `until` 为 null。计划提交的响应同 `GET` 默认页。
- `POST /repair/{ticket}/take` 接收 `{worker,now,lease,count}`。`now` 是 0 至 4000000000000 的业务毫秒，`lease` 为 1 至 300000，`count` 为 1 至 8。优先领取序号较早的等待项或到期已可领取项，当前有效的租约不阻断后续文稿。每次领取产生不同的不透明回执，并递增领取次数。返回 `{ticket,rows:[{doc,rev,receipt,until,attempt}]}`，无可领取项时 `rows` 为空。
- `POST /repair/{ticket}/rebuild` 接收 `{worker,now,rows:[{doc,receipt}]}`，1 至 8 项；同篇文稿在一包只出现一次。任一回执无效、租约到期（`now >= until`）、已被重新领取或属于另一操作员时，返回 409 `{error:"lease",doc}`，不提交任何一项。一包成功返回 `{ticket,rows:[{doc,rev,state}]}`，保持请求顺序。当前版次发布索引并标记 published，过时版次标记 superseded 且保留最新索引；撤稿版次发布空索引。最终回执可用原操作员和回执值重放，即使租约到期或文稿后来改版。
- 如果本机索引程序无法提供有效协议回执，HTTP 返回 503 `{error:"indexer"}`，整包保留领取状态与既有索引，修复运维进程后可用旧回执继续。未登记的批次在详情、领取或维修时返回 404 `batch`。

旧纸刊卸载的索引可能已经标错版次或带有不完整的 UTF-8 区间。搜索应隐藏尚未重建的旧版投影和失真的单个命中，维修任务成功后正常返回当前文稿的命中。其他文稿的已发布索引照常可用。

## 编辑部检索与校样

- `GET /editorial/rank?q=词&limit=10` 以离线 Lunr 查询语言搜索当前已发布的正文。最多 25 项，返回 `{rows:[{id,rev,score,excerpt}]}`。英文词可用派生形式检索。`excerpt` 包含正文开头至多 120 个 Unicode 标量及 `truncated` 标志。撤稿、未发布的索引投影和旧索引指向的现行正文不参加排名；完成当前版索引维修后可见。错误查询返回 422。
- `GET /editorial/proof/{id}?from=1&to=2&mode=words` 比较指定历史版次，模式支持 `words`、`lines`、`sentences`、`characters`、`patch`。前四种返回顺序片段 `parts:[{type,text}]`，`type` 是 unchanged、added 或 removed。`characters` 使用 Unicode 标量。统一补丁模式返回 `patch`，从 `from` 版应用后必须精确还原 `to` 版。任一版次缺失返回 404，历史校样不改动当前索引、正文或版本。

相关性检索可携带 `desk` 参数以选用同名编辑终端的检索配置，省略时使用 `desk`。终端配置声明是否查询英文词的派生形式、是否保留停用词、分页上限和摘要字数。`line` 终端摘要截止于第一行，`flow` 终端保留换行并连续取字符。摘要始终按 Unicode 标量限制长度，截断任何正文时 `truncated` 为 true。超过该终端分页上限或传入未知终端返回 422。
