# 版本与来源

D3 沿用旧题的消息订阅和消费组业务类别。本版 Node 接入、Python 投递协调器、SQLite 状态与运营报表、协议示例和评测均为本题重新编写。本版未分发旧题的第三方代码摘录。没有新增上游源码或网络依赖。

订阅组检查点借鉴 [NATS JetStream consumer](https://github.com/nats-io/nats-server/blob/main/server/consumer.go)（Apache-2.0）的连续确认水位和未确认消息计数。本题自行实现租约时钟下的只读盘点、颜色队列延后到期、历史自留存与跨班差异。
