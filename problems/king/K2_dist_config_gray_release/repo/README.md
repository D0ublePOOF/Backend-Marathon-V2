# 栖霞发布台

现场配有两台柜机，各自接入同一项目的发布档案。值班台通过 HTTP POST /v1、/v2 或 /v3 加操作名提交 JSON。客户标识和工单号可以包含任意 Unicode 文本。控制端、业务存储和分流引擎通过本机独立进程工作。

裁判注入所需的共享依赖路径。运行 python -B tests/smoke_service.py 可回放公开流程，python -m ops.replay samples/kiosk-map.json 可查看单个回放的响应。端口与临时数据库由启动程序创建。

接口契约见 docs，产品档案和历史报表列于 catalog。

三代发布包的字段与校验错误见 [发布包入账](docs/release-package.md)。

定期回滚、旧柜台退回和巡检契约见 [定期回滚调度](docs/deferred-review.md)。

发布观察席的签单、调席和临时排班规程见 [现场观察席](docs/watch-floor.md)。
