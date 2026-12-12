# 结账移交清单

`POST /handoff/:version/:operation` 支持 v1、v2、v3，版本字段别名见 `imports/handoff-aliases.json`。`import` 接收 JSON 或 `{document: <YAML 字符串>}`。YAML 限 64 KiB，采用纯文本标量、映射及序列，不需要给前导零或大整数工单名加引号。`export` 接收同样的标识，还可通过 `format: "yaml"` 返回 JSON 包装的 `{document: ...}` 归档文本。

v3 导入要求 `tenant`, `manifest`, `schedule`, `revision`，以及 1–24 条 `items`。每项有 `period`（`YYYY-MM`）和 `seal`。清单内账期与凭证号均唯一，顺序有意义。字段别名和值同时出现时要求相同。文本标识原样，不能为空或超过 512 UTF-8 字节。`revision` 为正 64 位十进制字符串。

必须查找指定租户、日历和版次，保留版次对应的截止时刻。版次不存在时返回 404 `schedule`。每一项需要该月在指定日历内、并存在同租户同月封存凭证，否则 409 `certificate`。同一租户、日历、版次和账期最多一次已入账发布，重复占用返回 409 `period_released`。先验证全部条目，任何失败均不留半张清单或占用月份。

首次成功返回 201。返回 `manifest`, `schedule`, `revision` 和按清单顺序排列的 `items`，每项含 `period`, `seal`, 零起始的 `position` 与原版绝对时刻 `due`。同租户同清单、相同日历、相同版次、条目和值及顺序相同的重试返回 200 及原回执，跨版本也一致。正文不同返回 409 `manifest_conflict`。导出只需租户与清单号，未知清单返回 404 `manifest`，历史凭证与日历的后续变动不影响原清单。
