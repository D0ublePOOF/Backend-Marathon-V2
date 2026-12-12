# 代理调用

GET /proxy/light 和 /proxy/export 为单次检查和导出。tariffs/ 内列出现行路由、老系统别名与工作量。现行使用 x-api-key 标识已分配的业务客户，旧入口使用 x-customer；客户文本区分大小写。GET /gateway/status 返回当前 circuitState 和连续 failures。

GET /gateway/traffic 接受 station（all、web、print，默认 all）以及 buckets（1 至 6 的单个十进制数字，默认 6）。非法参数返回 400 和 {"error":"INVALID_REPORT"}。同名参数重复也属非法。响应含 widthMs=1000、station、rows。每行 start 是按业务时钟向下取整的整秒毫秒数。行序从早到晚，最后一行是当前桶，未发生业务的桶所有计数都是 0，包括时钟起点之前的空桶。

每个完成的代理请求或批次只入一个桶，以最终响应完成时刻计。requests 为总请求数；admitted 为实际送出的单件或批次数；copies 为送出份数；units 为按准入时的实际费率累计的工作量。failures 是准入后以 5xx 或传输失败结束的请求数，同批多个 5xx 只记一次。limited、open、invalid 分别计本地额度拒绝、熔断拒绝、批次输入错误，三者都不计份数或额度。单件后端自身的 429、503 都是已准入的回执。web 和 print 分别统计新版与旧打印入口，all 按字段相加。状态查询、费率目录、报表和未识别的路由不入账。重启后从空表开始。业务时钟单调前进。

GET /gateway/traffic/delta 支持相同的 station 与 span（默认 1，范围 1 至 3）。最近 2×span 个桶一分为二，按该站点分别给出 previous、current 和 delta。两期均带 start、end（毫秒，左闭右开）、八项累计和 failureRateBps。基点取 floor(10000×failures/admitted)，该期无准入时为 null。delta 为 current 减 previous；任一期基点空时基点差为 null。响应同时给出 station、span。同名参数重复或值非法返回 400 和 INVALID_REPORT。
