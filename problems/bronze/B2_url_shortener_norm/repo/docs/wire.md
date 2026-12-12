# 投放服务接口

运行 `node src/server.js` 后控制台显示本次监听端口。创建短链使用 `POST /api/links`，报文字段为 target、alias、expires（Unix 毫秒，可省略）。旧卡片端使用 `POST /v1/cards`，对应 destination、short、until。读取使用 /r/{code} 或 /go/{code}，查询累计及 UTC 日点击数使用 /api/stats/{code}。报表回放使用环境变量 LINK_EDITION_TIME 指定本次系统时刻。
