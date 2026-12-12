# 来源

legacy_upstream 中的 TypeScript 历史参考取自 Durga1534/rate-limiter-api-gateway（MIT）。Express 路由设计参考 expressjs/express（MIT）。本题的 Rust 进程、代理适配、计量目录及回放对账为本次新写。

滚动班报借鉴 [Opossum](https://github.com/nodeshift/opossum/blob/main/lib/status.js)（Apache-2.0）按时间桶保留熔断观测数据的做法。这里独立实现六个桶，接入 Node 交付回执、Rust 准入结果、纸端费率和整批结算。
