# 冻结流水回放

createApp 接受 nowFn，返回非负、单调不减的毫秒数；upstreamHandler(path, req) 返回含 status、body 的回执。启动时可传 limiterConfig 与 breakerConfig，字段见默认配置。app.locals.close() 在关闭 HTTP 监听之后释放持久内核进程。
