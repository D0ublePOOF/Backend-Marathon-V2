# 命令入口

在题目根运行 node gateway/server.js，读取 PORT 后的端口。BILLING_DB 为共享 SQLite 路径，BILLING_PYTHON 可指定解释器。所有请求为 POST JSON，/counter/{op} 与 /batch/{format} 接收对象。启动时离线 g++ 编译计价器。
