from client import Client, same, accepted, burst


def start(c, amount=1000):
    accepted(c.call("open",account="甲",opening=str(amount)))
    accepted(c.call("open",account="乙",opening="0"))


def pay(c, ref, amount, fee):
    return c.call("post", **{"from":"甲","to":"乙","ref":ref,"amount":str(amount),"fee":str(fee)})


def seal(c, batch="night"):
    snap = accepted(c.call("closingPreview",batch=batch))
    accepted(c.call("closingCommit",batch=batch,revision=snap["revision"]))
    return snap


def ledger(c):
    start(c)
    accepted(pay(c,"Z/早",10,2))
    accepted(pay(c,"A/晚",20,3))
    accepted(c.call("reverse",ref="Z/早",undo="R/退"))
    return seal(c)


def read(c, account="甲", **fields):
    return c.call("closingTurnover", **{"batch":"night","account":account,**fields})


def print_page(c, account="甲", **fields):
    return c.call("legacyAccountTurnover", **{"sheet":"night","customer":account,**fields})


def rows(c, account="甲", **fields):
    return accepted(read(c,account,**fields)).get("entries")


def test_turnover_requires_published_close(db):
    """日切尚处于 pending 时查询账户周转表返回 PENDING。"""
    with Client(db) as c:
        start(c)
        c.call("closingPreview",batch="night")
        same(read(c), {"ok":False,"code":"PENDING"})


def test_turnover_superseded(db):
    """日切预览后发生新的过账，提交被标为 superseded 的日切，其账户周转表返回 SUPERSEDED。"""
    with Client(db) as c:
        start(c)
        snap=accepted(c.call("closingPreview",batch="night"))
        accepted(pay(c,"late",12,0))
        c.call("closingCommit",batch="night",revision=snap["revision"])
        same(read(c),{"ok":False,"code":"SUPERSEDED"})



def test_turnover_new_account(db):
    """已经发布的日切中没有后来开户的客户。即使实时账户存在，查旧日切仍返回 MISSING。"""
    with Client(db) as c:
        start(c)
        same(read(c), {"ok":False,"code":"MISSING"})
        seal(c)
        same(read(c,"陌生"),{"ok":False,"code":"MISSING"})
        same(rows(c,"乙"),[])
        accepted(c.call("open",account="新",opening="17"))
        same(read(c,"新"),{"ok":False,"code":"MISSING"})



def test_turnover_empty_opening(db):
    """只有开户、没有凭证的日切也有营业修订号。开户余额和期末余额相同，发生额为 0，页尾为 null。"""
    with Client(db) as c:
        start(c,91)
        snap=seal(c)
        result=accepted(read(c))
        same([result[k] for k in ("revision","opening","closing","debit","credit","entries","next")],["2","91","91","0","0",[],None])


def test_turnover_gross_sides(c):
    """借方和贷方分别累计绝对金额。转出两笔后再冲销第一笔，借方总额仍包含那两笔，冲销单独计贷方。"""
    r=accepted(read(c))
    same((r["debit"],r["credit"],r["closing"]),("35","12","977"))
    same([accepted(read(c,k))["revision"] for k in ("甲","乙","@fees")],["5"]*3)


def test_turnover_payee_components(c):
    """收款账户只计实收本金和退回的本金，不计手续费。其借贷发生额与期末余额都按该账户的分录计算。"""
    r=accepted(read(c,"乙"))
    same((r["debit"],r["credit"],r["closing"]),("10","30","20"))


def test_turnover_fee_account(c):
    """手续费账户 @fees 单独收取费用，冲销时原手续费按负分录返还，两侧发生额均保留。"""
    r=accepted(read(c,"@fees"))
    same((r["debit"],r["credit"],r["closing"]),("2","5","3"))


def test_turnover_posting_order(c):
    """凭证按实际过账修订升序排列，即使凭证号的排序相反。开户占用的营业修订不产生凭证行。"""
    same([(r["ref"],r["revision"]) for r in rows(c)],[("Z/早","3"),("A/晚","4"),("R/退","5")])
    same([r["running"] for r in rows(c)],["988","965","977"])



def test_turnover_reversal_kind(c):
    """冲销保留原凭证，另列 kind=R 的反向分录。查询付款方和收款方时冲销本金与手续费分别反向。"""
    rev=[[r for r in rows(c,account) if r["kind"]=="R"] for account in ("甲","乙")]
    same([[(r["ref"],r["delta"],r["revision"]) for r in x] for x in rev],[[("R/退","12","5")],[("R/退","-10","5")]])



def test_turnover_excludes_future_voucher(db):
    """日切后又收到新付款，实时余额会变。旧周转表的期末余额、分录和发生额保持首次发布时的值。"""
    with Client(db) as c:
        ledger(c)
        before=read(c)
        accepted(pay(c,"future",19,2))
        same(read(c),before)
        same(accepted(c.call("balance",account="甲"))["balance"],"956")


def test_turnover_later_reversal(db):
    """封卷后发生的冲销不回写旧日切，即使被冲销的原付款发生在旧日切内。"""
    with Client(db) as c:
        start(c)
        accepted(pay(c,"keep",31,4))
        seal(c)
        accepted(c.call("reverse",ref="keep",undo="undo"))
        r=accepted(read(c))
        same((r["closing"],[x["ref"] for x in r["entries"]]),("965",["keep"]))


def test_turnover_after_is_exclusive(c):
    """after 为上一条的营业修订，下一页严格从更大修订开始；允许数字字符串带前导零。"""
    same([r["revision"] for r in rows(c,after="0003")],["4","5"])
    r=accepted(read(c,after="9223372036854775807"))
    same((r["entries"],r["next"],r["debit"]),([],None,"35"))


def test_turnover_next_on_last_page(c):
    """恰好取完最后一条时 next 为 null。前面仍有后续符合条件的行时，next 为本页最后的修订字符串。"""
    first=accepted(read(c,limit=1))
    second=accepted(read(c,limit=2,after="3"))
    same((first["next"],second["next"]),("3",None))


def test_turnover_direction_in(c):
    """direction=in 只列 delta>0 的行。筛出付款方的冲销收入时，其 running 仍计算之前的全部支出。"""
    same([(r["ref"],r["running"]) for r in rows(c,direction="in")],[("R/退","977")])
    same([(r["ref"],r["delta"]) for r in rows(c,"乙",direction="out")],[("R/退","-10")])



def test_turnover_zero_amount_leg(db):
    """收取零手续费不产生费用分录。另一次确实收了手续费时，@fees 的 all 和 in 只显示那一次，out 为空。"""
    with Client(db) as c:
        start(c)
        accepted(pay(c,"free",5,0))
        accepted(pay(c,"charged",5,2))
        seal(c)
        same([(r["ref"],r["delta"],r["running"]) for r in rows(c,"@fees")],[("charged","2","2")])
        same(rows(c,"@fees",direction="in"),rows(c,"@fees"))
        same(rows(c,"@fees",direction="out"),[])


def test_turnover_totals_independent_of_page(c):
    """筛选方向、翻页和页大小只决定 entries 与 next。开户、期末、两侧发生额和冻结修订总是全期数。"""
    r=accepted(read(c,after="4",direction="out",limit=1))
    same([r[k] for k in ("debit","credit","closing","entries","next")],["35","12","977",[],None])



def test_turnover_invalid_revision_type(c):
    """after 必须是 1 至 32 位的非负十进制字符串。JSON 数字、负号和指数写法返回 INVALID。"""
    same([read(c,after=v) for v in (3,"-1","1e3")],[{"ok":False,"code":"INVALID"}]*3)
    same([read(c,after=v) for v in ("9223372036854775808","0"*33)],[{"ok":False,"code":"INVALID"}]*2)



def test_turnover_limit_is_integer(c):
    """limit 必须是 1 至 50 的 JSON 整数。0、51、布尔值和数字字符串都返回 INVALID。"""
    same([read(c,limit=v) for v in (0,51,True,"1")],[{"ok":False,"code":"INVALID"}]*4)


def test_turnover_direction_requires_known_name(c):
    """新版 direction 仅接受 all、in、out。旧端 side 仅接受 both、credit、debit。传其他值返回 INVALID。"""
    same((read(c,direction="credit"),print_page(c,side="in")),({"ok":False,"code":"INVALID"},)*2)


def test_turnover_old_desk(c):
    """旧端 legacyAccountTurnover 的 sheet、customer、since、rows、side 映射到新版字段。credit 与 in 返回同一组带冻结修订的行。"""
    r=accepted(print_page(c,side="credit",since="003",rows=1))
    same(r,accepted(read(c,after="3",direction="in",limit=1)))
    same([x["revision"] for x in r["entries"]],["5"])


def test_turnover_restart(db):
    """关闭并重新打开网关后，旧台账仍按原营业修订分页，包含冻结的逐笔余额。"""
    with Client(db) as c:
        ledger(c)
    with Client(db) as restarted:
        r=accepted(print_page(restarted,side="debit",rows=1))
        same((r["entries"][0]["ref"],r["next"],r["entries"][0]["running"]),("Z/早","3","988"))


def test_turnover_exact_cents(db):
    """开户和收付金额超过 2^53 时，原样用十进制字符串传输。每笔 running 与最终发生额按整分精确计算。"""
    with Client(db) as c:
        amount=9007199254741045
        start(c,amount)
        accepted(pay(c,"odd",9007199254740993,7))
        seal(c)
        r=accepted(read(c))
        same((r["opening"],r["debit"],r["closing"]), (str(amount),"9007199254741000","45"))


def test_turnover_total_exceeds_signed_sum(db):
    """同一笔大额款项反复过账和冲销，累计发生额可以超过 64 位整数。输出用十进制字符串，最终余额仍等于开户额。"""
    with Client(db) as c:
        n=900_000_000_000_000_000
        start(c,n)
        for i in range(11):
            accepted(pay(c,f"p{i}",n,0))
            accepted(c.call("reverse",ref=f"p{i}",undo=f"r{i}"))
        seal(c)
        r=accepted(read(c))
        same((r["debit"],r["credit"],r["closing"]),(str(11*n),str(11*n),str(n)))


def test_turnover_replayed_voucher_appears_once(db):
    """重复发送同一付款回执不会产生第二笔周转记录。封卷后通过两个端点读取，行的修订号和原付款一致。"""
    with Client(db) as c:
        start(c)
        accepted(pay(c,"original",9,1))
        accepted(pay(c,"original",9,1))
        seal(c)
        same([(r["ref"],r["revision"]) for r in rows(c)],[("original","3")])
        same(read(c),print_page(c))


def test_turnover_multiple_closings(db):
    """同一账户在两个不同修订封卷，两份周转数据并存；晚班新增的支出只出现在晚班周转表。"""
    with Client(db) as c:
        start(c)
        accepted(pay(c,"first",10,2))
        seal(c,"day")
        accepted(pay(c,"late",20,3))
        seal(c,"night")
        same((accepted(read(c,batch="day"))["closing"],accepted(read(c))["closing"]),("988","965"))


CASES = [
    test_turnover_requires_published_close,
    test_turnover_superseded,
    test_turnover_new_account,
    test_turnover_empty_opening,
    test_turnover_gross_sides,
    test_turnover_payee_components,
    test_turnover_fee_account,
    test_turnover_posting_order,
    test_turnover_reversal_kind,
    test_turnover_excludes_future_voucher,
    test_turnover_later_reversal,
    test_turnover_after_is_exclusive,
    test_turnover_next_on_last_page,
    test_turnover_direction_in,
    test_turnover_zero_amount_leg,
    test_turnover_totals_independent_of_page,
    test_turnover_invalid_revision_type,
    test_turnover_limit_is_integer,
    test_turnover_direction_requires_known_name,
    test_turnover_old_desk,
    test_turnover_restart,
    test_turnover_exact_cents,
    test_turnover_total_exceeds_signed_sum,
    test_turnover_replayed_voucher_appears_once,
    test_turnover_multiple_closings,
]


FROZEN_VIEWS = {
    test_turnover_gross_sides,
    test_turnover_payee_components,
    test_turnover_fee_account,
    test_turnover_posting_order,
    test_turnover_reversal_kind,
    test_turnover_after_is_exclusive,
    test_turnover_next_on_last_page,
    test_turnover_direction_in,
    test_turnover_totals_independent_of_page,
    test_turnover_invalid_revision_type,
    test_turnover_limit_is_integer,
    test_turnover_direction_requires_known_name,
    test_turnover_old_desk,
}
