# 员工当班领件单

分部随已发行的目录交付两叠单据。work_log 每行有 ticket、shift、number、kind。open 开件，带 owner 和 action。handover 转交，带接手人 owner。close 是结件，reopen 是原件复开。旧机纸条 paper_orders 的相应字段为 ref、slot、seq、op、staff、job，四种业务印为 O、T、C、R。分部可以省略其中一叠。两端都可能收到同一单据的副本。一个分部同一班的同一流水号只代表一张业务完全相同的单据。

流水号在每班重新编号，文件内允许晚到与乱序。先看班次，再看班内流水号，查到指定班当班结束为止。第一次开件记下单号、岗位动作、接件员工和开件次序。转交只对尚未结清的单生效，关闭期间送来的转交不生效。复开恢复原动作和最后一次实际持有人，沿用最初开件的先后。补送开件单也不会撤销后续的交班。

GET /desk/worklist?shift=14 按该次发行时本员工在第 14 班的菜单分单，返回 shift、ready、parked。两栏每行有 ticket、action，列当前仍归本人且尚未结清的单。据该班岗位能做的放 ready，暂不能做的留 parked。两栏内部都按最初开件先后排序。旧机 GET /handset/v1/worklist?shift=14 用 slot、todo、carry 返回相同内容，行字段为 ref、job。员工、部门、本班角色和岗位临调均取同一份发行。查往班或下一班不会更改线上排班。
