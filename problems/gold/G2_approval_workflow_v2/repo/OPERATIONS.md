# OA 档案室值班手册

在 repo 根目录执行 `python -B serve.py`，启动行会报告本机 HTTP 端口。Java 21 驻留单据状态，Python 工作进程编审表单。关闭标准输入会结束本站。状态范围是一次服务生命周期。

POST /api/templates/{code}/versions 发布模板。当前模板输入为 required_fields 与 nodes 数组，每个节点给出 name、mode（ANY 或 ALL）、approvers。旧桌面卡使用 fields 与 flow，节点使用 caption、threshold（one 或 everyone）、reviewers。GET /catalog/cards/{name} 可读取 leave、purchase、travel、equipment、relocation、tuition、overtime、supplier 八种历史卡。

POST /api/instances 接收 template_code、applicant、form_data 与 attachments。GET /api/instances/{id} 展示当前单据、所有轮次的附件与审批记录。POST /api/instances/{id}/decide 接收 approver、decision（approve 或 reject）和可选 comment。POST /api/instances/{id}/resubmit 接收 form_data 与新附件。列表中的文件名保留原文和提交顺序。

GET /api/instances/{id}/reports/desk 是老桌面只读摘要，step 从 1 开始计数。mail 报表按轮次列出全部文件，ballots 按轮次、节点、决定汇总票数。

GET `/api/instances/{id}/reports/timeline` 导出按修订号升序排列的 `events`。每项列出 `revision`、`operation`、`round`、`reference`、操作后 `outcome`、本次 `signatures` 和 `files`。`operation` 为 `open`、`vote`、`dispatch` 或 `resubmit`。签名中的 `node` 从 0 开始，非装袋记录的 `reference` 为空。

GET `/api/templates/{code}/compare/{from}/{to}` 对比两个已发行版本，两个版本可相同。未知模板或版本返回 404，反向或非正版本返回 400。`fields` 的 added、removed 各自使用新版、旧版的原序。`nodes` 按旧版节点顺序列出 changed 或 removed，再按新版节点顺序列出 added。重名节点按同名第几次出现对应，appearance 从 1 起。from、to 节点位置从 0 起。changed 记录位置、会签模式及新增撤出的人员，人员顺序同相应版本，纯人员换序不产生记录。

GET `/api/instances/{id}/reports/dossier` 将 `archive-v2` 档案及其校验值作为 `material`、`receipt` 返回。档案包含 serial、format 和 definition（绑定模板）、circulation（桌面状态）、intake（当前表单）、enclosures（附件）、reviews（票数）、posting（签收袋）、main（操作时间线）。所有部分必须来自同次读取。校验值是 material 的 ASCII JSON SHA-256 小写十六进制值，递归按键排序，分隔符为逗号和冒号，无空格，非 ASCII 使用 JSON 转义。

### 档案摘录

POST `/api/instances/{id}/excerpt` 接受 paths（按顺序列出 1 至 32 个 JSON Pointer，可重复）和可选的 expected_receipt。回包包括 serial、revision、receipt 和 rows，每行含原 path 与其 value。路径从 dossier.material 开始。空字符串取整个 material，斜线分隔键；~0 表示 ~，~1 表示 /。对象键按原文匹配，包括空键与数字键。数组索引用不带前导零的非负十进制整数，下标从 0 开始。路径语法或请求字段错误返回 400，路径有效但目标不存在返回 404。字符串、数字、布尔和 null 都是可取的值，不能继续下钻。整次摘录使用同一份档案快照和该档案的签章。expected_receipt 必须是 64 位小写十六进制，格式错返回 400；内容不符在查路径之前返回 409。整批全部取到才返回 200，摘录不会增加修订。

常用打印版式可用 preset 代替 paths。intake 按 /serial、/definition、/intake 出受理联；mailroom 按 /main/revision、/enclosures、/circulation 出附件联；dispatch 按 /posting、/reviews、/main/events 出签收联。preset 和 paths 不能一起提交，未知版式返回 400。
