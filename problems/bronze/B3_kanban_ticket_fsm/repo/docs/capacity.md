# 在制工单名额

向 `POST /board/capacity` 提交表单 `lane=copy&limit=2`。泳道名去两端空格，区分大小写。上限接受 0 到 2147483647 的十进制整数，非法为 400。新上限低于在制数时返回 409 `occupied`，保留原上限。`GET /board/capacity?lane=copy` 和设置成功都返回 `lane/limit/active/remaining`。未设上限时后两个数量中，`active` 照实计数，`limit` 和 `remaining` 为 null。

只有未归档的 active 工单占一个名额。移入时先检查各泳道此次新增的工单数；任何一条泳道超额，整笔返回 409 `capacity`，没有工单移栏或记入审计。桌面、手持和批处理共用名额。重复 ID 或留在原栏不再占一个。完成及归档立即释放名额。

`GET /board/occupancy` 返回 `lanes` 数组。每行与单泳道查询相同，包括有现役工单或已设上限的泳道，按泳道名升序。
