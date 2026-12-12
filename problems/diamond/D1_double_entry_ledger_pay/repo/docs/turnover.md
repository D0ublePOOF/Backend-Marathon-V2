# 日切账户周转表

closingTurnover(batch,account,after,limit,direction) 按已发布日切查询某一账户。批次或冻结账户缺失时返回 MISSING，尚在等待的批次返回 PENDING，旧批次已被更新业务取代则返回 SUPERSEDED。这里的账户包括 @fees 和期内没有发生额的账户。

成功返回 batch、account、revision、opening、closing、debit、credit、entries、next。金额（整分）和营业修订号均为十进制字符串。每条分录按营业修订升序给出 ref、kind（P 为原付款，R 为冲销）、revision、delta 和该笔之后的 running。opening 是开户余额，closing 是冻结期末余额。debit 是所有负分录绝对值的和，credit 是所有正分录的和。零手续费不产生费用分录。允许累计发生额超过 64 位，单次开户和付款仍按原有金额上限受理。

after 默认 "0"，是 1 至 32 个十进制字符的字符串，可带前导零，数值最大 9223372036854775807；只取严格大于它的行。limit 是 1 到 50 的 JSON 整数，默认 25。direction 为 all（默认）、in（正分录）、out（负分录）。分页和方向筛选只影响 entries 与 next。仍有下一条符合条件的行时，next 给出本页最后一条的修订，否则为 null。原单重放不重记，晚于冻结修订的凭证不入表。旧端 legacyAccountTurnover 的 sheet、customer、since、rows、side 对应上述五个字段，side 接受 both、credit、debit。非法字段返回 INVALID。
