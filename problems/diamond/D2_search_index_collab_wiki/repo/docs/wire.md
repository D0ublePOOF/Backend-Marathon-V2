# 文稿交接

运行 node gateway/server.js 后读取 PORT。WIKI_DB 指定 SQLite 文件。写稿 POST /write/{desk} 接收 JSON，formats 目录记录各终端的真实字段名及寻址单位。replace 用于建稿或整篇换稿，cut 用于替换左闭右开片段，retire 收回文稿。首次 expected 为 0。GET /search?word=... 与 GET /history/{doc} 查询倒排命中及各版原文。

文稿 ID 和正文使用完整 Unicode 字符，不能包含孤立代理码元。正文是空字符串时仍是有效版本。

## 交班索引重建

- `POST /index/plan/{desk}` 使用该终端格式定义里的文稿和版次字段，加一个至多 128 个 UTF-16 码元的非空 `ticket`。已保存的任意版次可排队。首个请求返回 201，未知版次返回 404。同一票号跨终端重试相同版次返回 200，并返回初始的坐标类型和工作单最终状态。用同一票号提交另一篇或另一版返回 409，不替换工作单。
- 票据 `{ticket, doc, rev, state, coordinates}` 的初始状态是 `pending`。字节终端收到 `octets`，其余收到 `characters`。不论选择哪种交接格式，公共检索的命中始终返回 UTF-8 字节范围。
- `POST /index/finish/{ticket}` 从持久化历史取正文，可在另一个进程完成工作单。仅在目标仍是最新版时重新发布索引，并将票据置为 `published`。如果创建计划后文稿有更新，记录 `superseded`，保留当前正文、历史和索引。撤稿重建发布的是空索引。空索引也可重复完成。同一个票据被并发或延迟重放时返回同一最终状态，不能再次写入索引。
- 本地索引进程中断时返回 503，相同工作单保持可重试，原有文稿及已发布索引仍可读。
- `GET /index/state/{doc}` 返回 `{rev,indexed,retired}`，表示当前版次、已发布索引的版次和是否撤稿。每次写稿成功后 `indexed` 等于 `rev`。
