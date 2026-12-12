# 看板交接

建卡时也把泳道名的首尾空格去掉。两台用不同空格写法录入同一泳道时，班报与排号表共用；大小写不同的泳道分别排号。

启动命令为 `java tools/Launch.java board.BoardServer`。所有写请求采用 POST 表单，查询使用 GET，响应为 JSON。create 接收 lane、title，card 查询 id，archive 接收 id。needs 将 needs 指定的前置卡加入 id 对应的卡。move 接收 id 和 state。批量移动接收逗号分隔的 ids 和 state。旧版 column 接收 ticket 和 column。路由前缀及报表例子见本目录。

- GET `/board/roster?lane=print` 返回按印刷号码升序的 `cards`。
- GET `/board/audit?offset=0&limit=50` 返回按发生顺序的 `events`。前置登记与栏位移动反映实际发生的变更。
