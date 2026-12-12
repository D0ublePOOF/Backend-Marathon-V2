# 来源记录

此题沿用原题发布管控题材。旧版记录列有 borys25ol/fastapi-realworld-backend、ksingh11/API-Lab 和 Durga1534/rate-limiter-api-gateway。此次重写的 Node 入口、SQLite 发布档案、Rust 引擎、配置档案和公开示例为赛题原创，未复制上述项目源文件。Express 来自裁判机共享环境。

发布包入口使用本地 Ajv 2020-12 编译并校验三代柜台的统一发布包，以发布包目录中的 schema 约束上传文档。随题保留实际 CommonJS 加载闭包及对应许可。Ajv 的三个调用点改用本地相对路径，fast-uri 一条注释按题库用词规范改写，其余上游文件与 npm 包一致。

| 包 | npm 版本 | npm 发布提交 | 许可文件 |
|---|---|---|---|
| ajv-validator/ajv | 8.17.1 | `9050ba1359fb` | `MIT`，`vendor/ajv/LICENSE` |
| fastify/fast-uri | 3.0.6 | `d40b400b0d13` | `BSD-3-Clause`，`vendor/fast-uri/LICENSE` |
| epoberezkin/fast-deep-equal | 3.1.3 | `d807ffc5013e` | `MIT`，`vendor/fast-deep-equal/LICENSE` |
| epoberezkin/json-schema-traverse | 1.0.0 | `6b45983cd762` | `MIT`，`vendor/json-schema-traverse/LICENSE` |

flagReview、flagCompare 把 flagd 使用的带类型、原因的开关读取方式与 RFC 6901 路径结合。路径在服务器端读取指定历史代的真实合成配置或上下文。Rust 继续计算当代客户的桶，封存票在共享 SQLite 中落盘。复核协议及实现由本题编写，未分发两个新参考项目的源码。 [open-feature/flagd（Apache-2.0）](https://github.com/open-feature/flagd) · [qri-io/jsonpointer（MIT）](https://github.com/qri-io/jsonpointer)

参考 Google OR-Tools 的跨班共同排班场景；观察席的签件、临时排班和实际换席路径由本题独立设计和实现。[排班示例](https://developers.google.com/optimization/scheduling/employee_scheduling) · [项目和许可](https://github.com/google/or-tools)
