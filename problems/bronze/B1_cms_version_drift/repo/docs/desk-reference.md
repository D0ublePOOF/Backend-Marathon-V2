# 旧柜台业务约定

新稿从 draft 第 1 版起，刊发进入 published，撤回回到 draft。编辑、刊发和撤回每发生一次实际变更，就保存当时的标题、正文、状态和连续版号，历史按先后排列。已刊稿再刊、草稿再撤，都返回原有快照，包括原版号和时间。两台同时签同一稿都返回 200，但只能留一次刊发记录。重开同一个 SQLite 库后，历史和刊次仍可核对。

标题和正文去掉首尾空白后都须有内容，空白包括 Unicode 空白。缺内容的单篇签发返回 400，保留可编辑的原稿。已刊稿编辑返回 409，撤回后才可修改。读者地址沿用现有标题规范化规则，中英文同样处理。重名时从 -2、-3 起取可用后缀；改名不与本稿冲突，仍可使用的地址应保留，释放的旧地址可再分配。

管理端与纸刊台逐篇交接，照名单中第一次出现的顺序处理，同一 ID 只算一次。能刊的进成功清单，其余按原因搁置。整批重送沿用已刊版本。按栏目导出时只列该栏目已刊稿，按 ID 排序，每行 issue 是那篇稿当前已刊快照的版号。

单篇走 POST /api/articles/{id}/publish 或 /unpublish。可省略 approved_version。显式传值必须是正的 JSON 整数，非法返回 400、error=invalid_approval。与现版不符返回 409、error=stale_approval，并带 current_version。未找到稿件返回 404。被拒的签发不改变稿件或历史。

POST /api/admin/batch-publish 的 article_ids 对应回单的 published、skipped；POST /press/v1/handover 的 stories 对应 accepted、held。搁置项有 id 和 reason，缺稿为 not_found、内容不齐为 incomplete_copy。GET /press/v1/edition?section=栏目 供纸刊取稿。
