# 复核某一代客户实际读到了什么

向 `POST /:version/flagReview` 发送 tenant、subject、environment、application、target、queries，可选 context。比如核对客户是否从历史代 3 读到了对象键“门店/营业”。

```json
{"tenant":"East","subject":"001","environment":"prod","application":"pos","target":3,"context":{"门店":"南京"},"queries":[{"id":"核对","path":"/门店~1营业","kind":"boolean","fallback":false,"when":{"path":"/门店","op":"prefix","value":"南"}}]}
```

按 target 所在历史代的盐、阈值和稳定/候选发布决定 release，再合成那一版配置。回执有 subject、generation、release、bucket、results。每项结果恰含 id、reason 和 value，按收到的顺序给出。客户、工单、查询 ID、环境和应用都保留原文，不能全空白或多于 192 个 UTF-8 字节。target 和下文的 source 都是非负安全 JSON 整数。未知代数返回 404 unknown_generation。

queries 必须为 1–32 项，每项只含 id、path、kind、fallback，可选 when。ID 在本批内唯一。空路径定位整份文档，其余路径须用 / 开头，~1 是 /，~0 是 ~，每个片段只解码一次。其他 ~ 转义无效。对象按原始键查找；数组只接受零或无前导零的非负十进制下标。越界、-、错误下标和在标量内继续查找都取不到值。kind 支持 string、boolean、integer、number、object、array、null。整数也属于 number；布尔不属于整数。fallback 必须存在且符合该类型。

context 默认是空对象。when 的 path 也按上述规则取上下文字段。exists 只含 path、op，字段显式为 null 或 false 仍是存在。其他操作须另传 value。eq 递归比较 JSON，对象键序无关、数组有序，布尔与数字不同。oneOf 将字段与候选数组的每项作同样比较。prefix 区分大小写，需字符串操作数；contains 检查实际数组是否有匹配值；gte 按数字比较。上下文字段不存在或实际类型不对时，条件不成立。条件不成立优先返回 CONTEXT；随后依次检查 MISSING（配置中取不到值）、TYPE（配置值不符类型）。这三种都返回 fallback。其余返回 VALUE 和实际的配置值，包括 false、零、null、空串、空数组、空对象。报文结构或操作数格式不合规定返回 422 flag_packet。

flagCompare 另传 source，按同一份客户、上下文与有序 queries，分别对 source 和 target 取值。返回 before、after 两份完整回执，changed 按查询顺序列出原因或值发生变化的 ID。flagFreeze 另传 request，将 request、review 两个字段封存。同工单等价重发返回首次内容，改客户、环境、应用、目标代、上下文或有序查询返回 409 flag_conflict。比较对象时不考虑属性顺序。封存错误不占票，不推进发布代。flagReceipt 只需 tenant、request，未知票号或其他租户的票返回 404 flag_receipt。全部成功响应均为 200。三代沿用现有客户端字段别名。
