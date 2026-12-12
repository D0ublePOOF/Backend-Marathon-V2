# 分部岗位与交班预览

分部名册可带 `role_overrides` 对象。每个具名岗位完整替换总部同名定义，`{}` 表示该岗位没有动作、没有上级。分部也可增加自己的岗位。所有继承都在该分部替换后的岗位表内查找。其他分部照常使用自己的岗位表。岗位定义必须是对象，`actions`、`includes` 出现时必须是字符串数组。当前发行结构无效，读取返回 503。

`GET /desk/handover?shift=12` 返回当前员工的 `tenant/user/roster/edition/from/to/gained/lost/kept`。取同一份发行文件，按现班和指定班次分别计算菜单，再按显示目录顺序列出新增、撤下和两班都有的动作。指定班次接受 0 至 2147483647 的十进制数字串，可比现班早。缺少或无效时返回 400 `invalid_shift`。员工没有排班返回 404 `no_assignment`。预览不改排班、目录或在线菜单。

旧机 `GET /handset/v1/handover?shift=12` 的字段依次为 `organisation/badge/roster/revision/from/to/add/remove/keep`。三个动作列表每项为 `{"code":"动作名"}`。
