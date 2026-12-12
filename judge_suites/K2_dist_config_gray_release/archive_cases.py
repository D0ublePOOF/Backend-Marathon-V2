import json
import sqlite3
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from engine_cases import assert_pipe_deadline, restart_calculator, find_engine
from historical import install_archive, reply_tuples
from sample import same, post, bucket, digest
from deferred import equal, mark
from patrol_cases import patrol_command, run_daemon


def schedule_message(s, op, body, expected, version="v3", station=0):
    actual = s.send(op, body, version, station)
    equal(actual, expected)
    return actual[1]


def resolve(s, tenant, subject, station=0):
    return post(s,"resolve",tenant,subject=subject,environment="production",application="till",station=station)


check = same


def package_strict_atomic(s):
    '旧柜台发布包携带错误配置层级、混用别名、多余字段、越界权重、缺种子或不安全的数字修订时整包退回，代数和回执表不动；未知版本返回 404。'
    given = install_archive(s.env["SERVICE_DB"], "package_strict_atomic")
    t = given["t"]
    v1 = given["v1"]
    invalid = (
        {**v1, "segments": {"applications": {"till": ["wide"]}}},
        {**v1, "request": "unlock"},
        {**v1, "comment": "floor display"},
        {**v1, "percent_bp": 10001},
        {key: value for key, value in v1.items() if key != "campaign"},
        {**v1, "base": 9007199254740992},
    )
    for packet in invalid:
        check(s.send("publish-package", packet, "v1", 1), (422, {"error": "invalid_package"}))
    check(post(s,"plan",t)["generation"], 0)
    check(post(s,"report",t,report="tickets")["rows"], [])
    check(s.send("publish-package", v1, "v4"), (404, {"error": "version"}))


def package_receipt_across_ingress(s):
    '用旧柜台发包，再从另外两版及普通发布接口提交同一业务内容，四次都得到同一张回执。'
    given = install_archive(s.env["SERVICE_DB"], "package_receipt_across_ingress")
    t = given["t"]
    v1 = given["v1"]
    first = s.send("publish-package", v1, "v1", 1)
    check(first[0], 200)
    v2 = dict(project=t, change_id="unlock", if_generation=0, basis_points=10000,
              cohort_seed="cohort-A", document=v1["segments"])
    v3 = dict(tenant=t, request="unlock", expect=0, weight=10000, salt="cohort-A", config=v1["segments"])
    check(s.send("publish-package", v2, "v2", 0), first)
    check(s.send("publish-package", v3, "v3", 1), first)
    check(s.send("publish", v3, "v3", 0), first)


def package_changes_overlay_and_rollback(s):
    '另一柜台读到发包后的颜色与站点版式；回滚到初始代后，旧柜台须读到原颜色。'
    given = install_archive(s.env["SERVICE_DB"], "package_changes_overlay_and_rollback")
    base = given["base"]
    t = given["t"]
    next_read = resolve(s,t,"night",station=0)
    check((base["generation"],next_read["generation"],next_read["values"]["color"]),(0,1,"jade"))
    check(next_read["values"]["layout"], "wide")
    post(s,"rollback",t,request="night-back",expect=1,target=0,station=1)
    check(resolve(s,t,"night")["values"]["color"],"charcoal")


def sample_binary_witness(s):
    '仅有第一代发布时，用包含组合字符、空格和 emoji 的名单申请抽样，回执签章按名单的字节排序、分桶和命中位计算。'
    given = install_archive(s.env["SERVICE_DB"], "sample_binary_witness")
    name = given["name"]
    salt = given["salt"]
    roster = ["Cafe\u0301", "Café", " A ", "A", "商户/票", "x\t🍎"]
    weight = bucket(salt,"Café")
    assert 1 <= weight <= 9999
    witness, expected = digest(1,salt,weight,roster)
    fields = {"namespace":name,"ticket":" 票 #1 ","rewind":1,"percent_bp":weight,"visitors":roster}
    same(s.send("sampleStage",fields,"v1",0),(200,{"ticket":" 票 #1 ","target":1,"weight":weight,"witness":witness}))


def sample_receipt_semantics(s):
    '旧柜台已登记的名单，桌面版逆序提交应返回原回执；同票增加一名访客则返回 request_conflict。'
    given = install_archive(s.env["SERVICE_DB"], "sample_receipt_semantics")
    fields = given["fields"]
    name = given["name"]
    roster = given["roster"]
    weight = given["weight"]
    replay = {"project":name,"change_id":" 票 #1 ","generation_id":1,"basis_points":weight,"clients":roster[::-1]}
    same(s.send("sampleStage",replay,"v2",1),s.send("sampleStage",fields,"v1",0))
    same(s.send("sampleStage",{**replay,"clients":roster+['new']},"v2",1),(409,{"error":"request_conflict"}))


def sample_bad_roster_generation(s):
    '名单出现重复原文时返回 422 invalid_sample_spec；指向不存在的历史代返回 404 unknown_generation。'
    given = install_archive(s.env["SERVICE_DB"], "sample_bad_roster_generation")
    replay = given["replay"]
    same(s.send("sampleStage",{**replay,"change_id":"duplicate","clients":["A","A"]},"v2",1),
         (422,{"error":"invalid_sample_spec"}))
    same(s.send("sampleStage",{**replay,"change_id":"wrong generation","generation_id":999},"v2",1),
         (404,{"error":"unknown_generation"}))


def sample_view_cutoff_equality(s):
    '从已登记的抽样读名单，按 UTF-8 排序输出实际分桶，恰好等于权重的访客归稳定版。'
    given = install_archive(s.env["SERVICE_DB"], "sample_view_cutoff_equality")
    expected = given["expected"]
    name = given["name"]
    view = post(s,"sampleView",name, sample=" 票 #1 ")
    same(view["entries"],expected)
    assert next(row for row in view["entries"] if row["subject"] == "Café")["candidate"] is False


def sample_rebuild_historical_projection(s):
    '新版本已经发布，旧名单的索引被清空后重启。错误签章拒修，正确签章重建旧名单且重复修复不增计数，也不改当前发布代。'
    given = install_archive(s.env["SERVICE_DB"], "sample_rebuild_historical_projection")
    candidate = given["candidate"]
    name = given["name"]
    view = given["view"]
    witness = given["witness"]
    with closing(sqlite3.connect(s.env["SERVICE_DB"],timeout=3)) as db, db:
        db.execute("UPDATE sample_index SET stamp='outdated',entries=? WHERE tenant=?",(json.dumps([]),name))
    s.restart(1)
    same(s.send("sampleRebuild",{"tenant":name,"sample":" 票 #1 ","witness":"wrong"},"v3",1),
         (409,{"error":"witness_mismatch"}))
    restored=post(s,"sampleRebuild",name,station=1,sample=" 票 #1 ",witness=witness)
    same(restored,{**view,"rebuilds":1})
    same(post(s,"sampleRebuild",name,sample=" 票 #1 ",witness=witness),restored)
    same(post(s,"plan",name),candidate)


def sample_approval_from_old_generation(s):
    '名单属于过去版本，即使用正确签章和当前代号申请批准，仍返回 409 stale_generation。'
    given = install_archive(s.env["SERVICE_DB"], "sample_approval_from_old_generation")
    name = given["name"]
    witness = given["witness"]
    same(s.send("sampleApprove",{"tenant":name,"sample":" 票 #1 ","request":"old","expect":3,"witness":witness}),
         (409,{"error":"stale_generation"}))


def impact_compares_two_archives(s):
    '从第三代往第一代的检查点做影响评审，比对每个历史访客的分桶、发布版和配置路径差异，并保持原始字节排序。'
    given = install_archive(s.env["SERVICE_DB"], "impact_compares_two_archives")
    old = given["old"]
    roster = given["roster"]
    source = given["source"]
    tenant = given["tenant"]
    witness = given["witness"]
    specification={"tenant":tenant,"request":"review A","sample":" 票 #1 ","checkpoint":"history-park",
                   "source":3,"witness":witness,"environment":"production","application":"till"}
    review=post(s,"impactReview",tenant,**{key:value for key,value in specification.items() if key!="tenant"})
    sorted_roster=sorted(roster,key=lambda value:value.encode("utf-8"))
    same([row["subject"] for row in review["impact"]],sorted_roster)
    for row in review["impact"]:
        label=row["subject"]
        before,after=bucket(source["salt"],label),bucket(old["salt"],label)
        left=source["candidate"] if before<source["weight"] else source["stable"]
        right=old["candidate"] if after<old["weight"] else old["stable"]
        same(row,{"subject":label, "before":{"bucket":before,"release":left},
                  "after":{"bucket":after,"release":right},
                  "changed": ["/layout"] if (left==1)!=(right==1) else []})


def impact_receipt_scope(s):
    '旧柜台换一套字段重交已有评审返回原报告；同票变更应用名则冲突。'
    given = install_archive(s.env["SERVICE_DB"], "impact_receipt_scope")
    review = given["review"]
    tenant = given["tenant"]
    witness = given["witness"]
    replay={"namespace":tenant,"ticket":"review A","sample_ticket":" 票 #1 ","archive_ticket":"history-park",
            "previous":3,"seal":witness,"stage":"production","service":"till"}
    same(s.send("impactReview",replay,"v1",1),(200,review))
    same(s.send("impactReview",{**replay,"service":"runner"},"v1",1),(409,{"error":"request_conflict"}))


def impact_rejects_damaged_projection(s):
    '已登记评审的摘要索引损坏时拒绝应用并返回 inconsistent_impact，修复签章错误也应拒绝。'
    given = install_archive(s.env["SERVICE_DB"], "impact_rejects_damaged_projection")
    apply = given["apply"]
    tenant = given["tenant"]
    with closing(sqlite3.connect(s.env["SERVICE_DB"],timeout=3)) as db, db:
        db.execute("UPDATE impact_summary SET report='[]' WHERE tenant=?",(tenant,))
    same(s.send("impactApply",apply,"v3",1),(503,{"error":"inconsistent_impact"}))
    same(s.send("impactRepair",{**apply,"stamp":"old"},"v3",1),(409,{"error":"impact_stamp_mismatch"}))


def impact_repairs_once(s):
    '同一已损坏评审从不同柜台凭正确摘要修复两次，只重建一份报告、增加一次 repairs。'
    given = install_archive(s.env["SERVICE_DB"], "impact_repairs_once")
    review = given["review"]
    signature = given["signature"]
    tenant = given["tenant"]
    fixed=post(s,"impactRepair",tenant,station=1,request="review A",stamp=signature)
    same(fixed,{**review,"repairs":1})
    same(post(s,"impactRepair",tenant,request="review A",stamp=signature),fixed)


def engine_deadline_preserves_review(s):
    '本地分桶引擎读不动大名单时，影响评审在约定时限内失败并且没有回执；下一次申请能换新引擎成功。'
    given = install_archive(s.env["SERVICE_DB"], "engine_deadline_preserves_review")
    tenant = given["tenant"]
    assert_pipe_deadline(s, tenant)


def impact_applied_replay(s):
    '预约发布已经应用评审后，两柜台再用普通评审入口并发应用，均返回同一代；重启后报告和当前代都可核对。'
    given = install_archive(s.env["SERVICE_DB"], "impact_applied_replay")
    apply = given["apply"]
    fixed = given["fixed"]
    plan = given["plan"]
    signature = given["signature"]
    tenant = given["tenant"]
    winning=s.simultaneous([("impactApply",apply,"v3",0),
                            ("impactApply",{"project":tenant,"change_id":"review A","if_generation":3,
                                            "impact_mark":signature},"v2",1)])
    same(winning,[(200,plan)]*2)
    s.restart(1)
    same(post(s,"impactView",tenant,station=1,request="review A"),{**fixed,"applied":winning[0][1]})
    same(post(s,"plan",tenant,station=0),winning[0][1])


def sample_approval_bad_witness(s):
    '待批名单票号和发布代正确但封印错误时，批准返回冲突，不产生下一代。'
    given = install_archive(s.env["SERVICE_DB"], "sample_approval_bad_witness")
    packet = given["packet"]
    tenant = given["tenant"]
    status, _=s.send("sampleApprove",{**packet,"witness":"0000000000000000"},"v3",1)
    same(status,409)

    same(post(s,"plan",tenant)["generation"],1)


def sample_approval_two_desks(s):
    '同一份抽样经新版和桌面版并发批准，两边只得到一代新计划，权重来自冻结样本。'
    given = install_archive(s.env["SERVICE_DB"], "sample_approval_two_desks")
    packet = given["packet"]
    t = given["t"]
    tenant = given["tenant"]
    calls=[("sampleApprove",packet,"v3",0),
           ("sampleApprove",{"project":tenant,"sample_id":"gate","change_id":"approve","if_generation":1,
                             "checkpoint_seal":t["witness"]},"v2",1)]
    replies=s.simultaneous(calls)
    same(replies[0],replies[1])
    same(replies[0][0],200)
    same(replies[0][1]["plan"]["weight"],4666)
    same(replies[0][1]["plan"]["generation"],2)


def sample_approval_replay_and_conflict(s):
    '已批准后重启和重发同一审批票仍返回原答；改票号不能二次使用名单，同票改名单优先报 request_conflict。'
    given = install_archive(s.env["SERVICE_DB"], "sample_approval_replay_and_conflict")
    packet = given["packet"]
    replies = reply_tuples(given["replies"])
    s.restart(0)
    same(s.send("sampleApprove",packet,"v3",0), replies[0])
    same(s.send("sampleApprove",{**packet,"request":"another","expect":2},"v3",1),(409,{"error":"sample_used"}))
    same(s.send("sampleApprove",{**packet,"sample":"absent"},"v3",1),(409,{"error":"request_conflict"}))


def sample_report_matches_history(s):
    '查样本台账时能读到首次审批票、正确的末页游标，且历史代内容与批准时一致。'
    given = install_archive(s.env["SERVICE_DB"], "sample_report_matches_history")
    replies = reply_tuples(given["replies"])
    tenant = given["tenant"]
    report=post(s,"sampleReport",tenant,count=1)
    same(report["rows"][0]["approved_request"],"approve")
    same(report["next"],None)
    same(post(s,"history",tenant,target=2),replies[0][1]["plan"])


def schedule_frozen_open(s):
    '用旧版字段预约超出 JS 安全整数范围的时刻，保留十进制文本；改时刻、发不安全数字或换审批签章均被相应错误拒绝。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_frozen_open")
    legacy = given["legacy"]
    main = given["main"]
    stamp = given["stamp"]
    start = given["start"]
    ticket = given["ticket"]
    call = partial(schedule_message, s)
    opening={"request":ticket,"review":"review A","stamp":stamp,"due":str(start)}
    open_v1={**legacy,"impact_ticket":"review A","approval_mark":stamp,"fire_at":str(start)}
    call("scheduleOpen",open_v1,(200,opening),"v1",1)
    call("scheduleOpen",{**main,"review":"review A","stamp":stamp,"due":str(start+1)},
         (409,{"error":"request_conflict"}))
    call("scheduleOpen",{**main,"request":"bad clock","review":"review A","stamp":stamp,"due":start},
         (422,{"error":"invalid_schedule_time"}))
    call("scheduleOpen",{**main,"request":"bad stamp","review":"review A","stamp":"old","due":"12"},
         (409,{"error":"impact_stamp_mismatch"}))


def schedule_claim_time_and_receipt(s):
    '预约到期前不可领取，到点按租期、原始持有人、时刻生成签章；桌面旧版重试复用回执，另一条领取消息不能挤占有效租约。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_claim_time_and_receipt")
    main = given["main"]
    owner = given["owner"]
    second = given["second"]
    stamp = given["stamp"]
    start = given["start"]
    tenant = given["tenant"]
    ticket = given["ticket"]
    call = partial(schedule_message, s)
    claim={**main,"message":" 领件 e\u0301 ","owner":owner,"now":str(start),"duration":"5"}
    want={"epoch":1,"deadline":str(start+5),"lease":mark(tenant,ticket,stamp,owner,1,start,start+5)}
    call("scheduleClaim",{**claim,"now":str(start-1)},(409,{"error":"schedule_not_due"}))
    call("scheduleClaim",{**claim,"duration":"05"},(422,{"error":"invalid_schedule_time"}))
    call("scheduleClaim",claim,(200,want))
    claim_old={**second,"delivery_id":claim["message"],"station_id":owner,"observed_at":str(start),"lease_ms":5}
    call("scheduleClaim",claim_old,(200,want),"v2",1)
    call("scheduleClaim",{**claim,"message":"another"},(409,{"error":"schedule_leased"}))


def schedule_return_fences_clock(s):
    '交回时旧签章返回 lease_stale；正确交回后状态为 waiting，随后更早的领取时刻被拒绝。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_return_fences_clock")
    claim = given["claim"]
    legacy = given["legacy"]
    owner = given["owner"]
    start = given["start"]
    want = given["want"]
    call = partial(schedule_message, s)
    returned={**legacy,"envelope":"交回 e\u0301","cashier":owner,"clock_ms":str(start+3),
              "dispatch_mark":want["lease"],"handback_note":"清点中 🍐 \t"}
    call("scheduleReturn",{**returned,"dispatch_mark":"old"},(409,{"error":"lease_stale"}),"v1",1)
    call("scheduleReturn",returned,(200,{"state":"waiting","epoch":1}),"v1",1)
    call("scheduleClaim",{**claim,"message":"early","now":str(start+2)},(409,{"error":"schedule_clock_behind"}))


def schedule_old_delivery_replay(s):
    '新班次领取后重放前一轮交回仍回原答，不会释放新租约；用原消息号修改交回备注报 delivery_conflict。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_old_delivery_replay")
    main = given["main"]
    other = given["other"]
    returned = given["returned"]
    stamp = given["stamp"]
    start = given["start"]
    tenant = given["tenant"]
    ticket = given["ticket"]
    call = partial(schedule_message, s)
    next_claim={**main,"message":"next","owner":other,"now":str(start+3),"duration":"4"}
    second_lease={"epoch":2,"deadline":str(start+7),"lease":mark(tenant,ticket,stamp,other,2,start+3,start+7)}
    call("scheduleClaim",next_claim,(200,second_lease))
    call("scheduleReturn",returned,(200,{"state":"waiting","epoch":1}),"v1",1)
    call("scheduleReturn",{**returned,"handback_note":"changed"},(409,{"error":"delivery_conflict"}),"v1",1)


def schedule_expiry_boundary(s):
    '到期前一毫秒扫描不收回，到期时旧持有人提交应返回 lease_stale。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_expiry_boundary")
    main = given["main"]
    other = given["other"]
    second_lease = given["second_lease"]
    start = given["start"]
    tenant = given["tenant"]
    call = partial(schedule_message, s)
    call("scheduleSweep",{"tenant":tenant,"now":str(start+6)},(200,{"expired":[]}))
    commit={**main,"message":"late","owner":other,"now":str(start+7),"lease":second_lease["lease"],"expect":3}
    call("scheduleCommit",commit,(409,{"error":"lease_stale"}))


def schedule_contended_reclaim(s):
    '租约过期时两柜台用两代字段同时重发同一领取，只进入一次下一 epoch，两边拿同一租约签章。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_contended_reclaim")
    claim = given["claim"]
    claim_old = given["claim_old"]
    owner = given["owner"]
    stamp = given["stamp"]
    start = given["start"]
    tenant = given["tenant"]
    ticket = given["ticket"]
    desired={**claim,"message":"new race","now":str(start+7)}
    contenders=[("scheduleClaim",desired,"v3",0),
                ("scheduleClaim",{**claim_old,"delivery_id":"new race","observed_at":str(start+7)},"v2",1)]
    third={"epoch":3,"deadline":str(start+12),"lease":mark(tenant,ticket,stamp,owner,3,start+7,start+12)}
    equal(s.simultaneous(contenders),[(200,third)]*2)


def schedule_sweep_once(s):
    '两个柜台同一时刻并发清理过期预约，只有一个报告这条预约，另一个返回空清单。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_sweep_once")
    start = given["start"]
    tenant = given["tenant"]
    ticket = given["ticket"]
    sweep=[("scheduleSweep",{"tenant":tenant,"now":str(start+12)},"v3",0),
           ("scheduleSweep",{"project":tenant,"observed_at":str(start+12)},"v2",1)]
    equal(sorted(tuple(reply[1]["expired"]) for reply in s.simultaneous(sweep)),[(),(ticket,)])


def schedule_commit_checks_persisted_lease(s):
    '清理后再领的预约，旧围栏或旧发布代都不能提交；持久化租约被写坏时，即使客户端回送该值也返回 inconsistent_lease。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_commit_checks_persisted_lease")
    claim = given["claim"]
    main = given["main"]
    owner = given["owner"]
    stamp = given["stamp"]
    start = given["start"]
    tenant = given["tenant"]
    third = given["third"]
    ticket = given["ticket"]
    call = partial(schedule_message, s)
    fourth={"epoch":4,"deadline":str(start+17),"lease":mark(tenant,ticket,stamp,owner,4,start+12,start+17)}
    call("scheduleClaim",{**claim,"message":"after sweep","now":str(start+12)},(200,fourth))
    ready={**main,"message":"commit 1","owner":owner,"now":str(start+13),"lease":fourth["lease"],"expect":3}
    call("scheduleCommit",{**ready,"lease":third["lease"]},(409,{"error":"lease_stale"}))
    call("scheduleCommit",{**ready,"expect":2},(409,{"error":"stale_generation"}))
    with closing(sqlite3.connect(s.env["SERVICE_DB"],timeout=3)) as db, db:
        db.execute("UPDATE review_schedule SET lease='unverified' WHERE tenant=? AND request=?",(tenant,ticket))
    call("scheduleCommit",{**ready,"lease":"unverified"},(503,{"error":"inconsistent_lease"}))
    with closing(sqlite3.connect(s.env["SERVICE_DB"],timeout=3)) as db, db:
        db.execute("UPDATE review_schedule SET lease=? WHERE tenant=? AND request=?",(fourth["lease"],tenant,ticket))


def engine_reconnect_atomic_commit(s):
    '领取已成功但本地引擎退出，第一次提交报 503 并保留租约与原代；下一次提交换新进程、只发布目标代。'
    given = install_archive(s.env["SERVICE_DB"], "engine_reconnect_atomic_commit")
    fourth = given["fourth"]
    old = given["old"]
    owner = given["owner"]
    ready = given["ready"]
    second = given["second"]
    start = given["start"]
    tenant = given["tenant"]
    ticket = given["ticket"]
    plan={**old,"generation":4}
    rival={**second,"delivery_id":"commit 1","station_id":owner,"observed_at":str(start+13),
           "lease_mark":fourth["lease"],"if_generation":3}
    dead_engine = restart_calculator(s, tenant, ticket, ready)
    equal(s.send("scheduleCommit",ready,"v3",0),(200,plan))
    assert find_engine(s.gates[0].process.pid) != dead_engine


def schedule_completed_delivery_replay(s):
    '已经办理完毕的消息跨两台柜台、重启后仍然返回原发布；另起一条提交消息被拒绝，旧预约的原始开单回执仍可取。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_completed_delivery_replay")
    open_v1 = given["open_v1"]
    opening = given["opening"]
    plan = given["plan"]
    ready = given["ready"]
    rival = given["rival"]
    call = partial(schedule_message, s)
    equal(s.simultaneous([("scheduleCommit",ready,"v3",0),("scheduleCommit",rival,"v2",1)]),[(200,plan)]*2)
    s.restart(1)
    call("scheduleCommit",rival,(200,plan),"v2",1)
    call("scheduleCommit",{**rival,"delivery_id":"new commit"},(409,{"error":"lease_stale"}),"v2",1)
    call("scheduleOpen",open_v1,(200,opening),"v1",1)


def schedule_audit_order(s):
    '完整换班、过期、再领和提交的预约，旧版查询保留全部事件的顺序、连续修订、交回备注和最终发布代。'
    given = install_archive(s.env["SERVICE_DB"], "schedule_audit_order")
    legacy = given["legacy"]
    opening = given["opening"]
    owner = given["owner"]
    plan = given["plan"]
    returned = given["returned"]
    status, audit=s.send("scheduleView",legacy,"v1",1)
    equal(status,200)
    equal({key:value for key,value in audit.items() if key!="events"},
          {**opening,"state":"complete","epoch":4,"owner":None,"deadline":None,"lease":None,"plan":plan})
    equal([event["type"] for event in audit["events"]],
          ["open","claim","return","claim","expire","claim","expire","claim","commit"])
    equal([event["revision"] for event in audit["events"]],list(range(1,10)))
    equal(audit["events"][2]["data"],{"epoch":1,"owner":owner,"reason":returned["handback_note"]})
    equal(audit["events"][-1]["data"],{"epoch":4,"owner":owner,"generation":4})


def patrol_daemon_wall_clock(s):
    '以真实时钟启动一次巡检守护程序，已过期预约出现在首轮回执；旧版柜台能读到相同回执。'
    given = install_archive(s.env["SERVICE_DB"], "patrol_daemon_wall_clock")
    stamp = given["stamp"]
    tenant = given["tenant"]
    daemon_receipt = run_daemon(s,tenant,stamp)
    assert s.send("schedulePatrol",{"namespace":tenant},"v1",1)[1]["last"] == daemon_receipt


def patrol_single_owner(s):
    '两名巡检员同时领取同一轮，只有一人取得固定截止时刻和租约；到期前再领仍报忙。'
    given = install_archive(s.env["SERVICE_DB"], "patrol_single_owner")
    start = given["start"]
    tenant = 'sample-board'
    run = partial(patrol_command, s, tenant)
    def competing(owner):
        return run(owner,"claim",start)
    with ThreadPoolExecutor(max_workers=2) as pool:
        winners = list(pool.map(competing,("交接 A","交接 B")))
    assert sorted(code for code, _ in winners) == [0,1], winners
    assert (1,{"error":"patrol_busy"}) in winners
    owner = ("交接 A","交接 B")[next(index for index, (code,_) in enumerate(winners) if code == 0)]
    first = next(data for code,data in winners if code == 0)
    assert first == {"epoch":2,"cutoff":str(start),"expires":str(start+3)}
    assert run(owner,"claim",start+2) == (1,{"error":"patrol_busy"})


def patrol_takeover_fences_former_owner(s):
    '在租约到期这一毫秒接班，接班人取得下一 epoch 并沿用最初的扫描截止，原持有人再交卷会被拒绝。'
    given = install_archive(s.env["SERVICE_DB"], "patrol_takeover_fences_former_owner")
    owner = given["owner"]
    start = given["start"]
    tenant = 'sample-board'
    run = partial(patrol_command, s, tenant)
    assert run(owner,"finish",start+3,2) == (1,{"error":"patrol_stale"})
    takeover = run("接班","claim",start+3)
    assert takeover == (0,{"epoch":3,"cutoff":str(start),"expires":str(start+6)}), takeover
    assert run(owner,"finish",start+3,2) == (1,{"error":"patrol_stale"})


def patrol_expiry_order_and_replay(s):
    '接班巡检按最初截止取应过期名单，按时间和原始名字排序；同参交卷复用回执，换周期冲突，下轮按 next_due 准时开始。'
    given = install_archive(s.env["SERVICE_DB"], "patrol_expiry_order_and_replay")
    requests = given["requests"]
    start = given["start"]
    tenant = given["tenant"]
    run = partial(patrol_command, s, tenant)
    expected = {"epoch":3,"cutoff":str(start),"next_due":str(start+1004),"expired":list(requests[:1])+sorted(requests[1:3])}
    assert run("接班","finish",start+4,3) == (0,expected)
    assert run("接班","finish",start+4,3) == (0,expected)
    assert run("接班","finish",start+4,3,period="20") == (1,{"error":"patrol_stale"})
    assert run("接班","claim",start+1003) == (1,{"error":"patrol_not_due"})
    assert s.send("scheduleView",{"tenant":tenant,"request":"later"})[1]["state"] == "leased"
    assert run("值守","claim",start+1004) == (0,{"epoch":4,"cutoff":str(start+1004),"expires":str(start+1007)})


def patrol_competes_with_new_claims(s):
    '巡检收回旧租约时两个柜台竞争重新领取，最多一人得手；历史里只留一次过期，再接一次领取，发布代不变。'
    given = install_archive(s.env["SERVICE_DB"], "patrol_competes_with_new_claims")
    start = given["start"]
    tenant = given["tenant"]
    run = partial(patrol_command, s, tenant)
    new_lease = {"tenant":tenant,"request":"later","message":"claim by B","owner":"new","now":str(start+1004),"duration":"900"}
    second_offer = {**new_lease,"message":"claim by C","owner":"guest"}
    with ThreadPoolExecutor(max_workers=3) as pool:
        patrol = pool.submit(run,"值守","finish",start+1004,4)
        claim_a = pool.submit(s.send,"scheduleClaim",new_lease,"v3",0)
        claim_b = pool.submit(s.send,"scheduleClaim",second_offer,"v3",1)
        code, receipt = patrol.result(timeout=4)
        outcomes = [claim_a.result(timeout=4),claim_b.result(timeout=4)]
    assert code == 0 and receipt["expired"] in ([],["later"]), (code,receipt)
    assert sorted(status for status,_ in outcomes)==[200,409], outcomes
    assert (409,{"error":"schedule_leased"}) in outcomes
    audit=s.send("scheduleView",{"tenant":tenant,"request":"later"})[1]
    assert audit["state"]=="leased" and audit["epoch"]==2
    assert [event["type"] for event in audit["events"]]==["open","claim","expire","claim"]
    assert s.send("schedulePatrol",{"project":tenant},"v2",1)[1]["last"] == receipt
    assert s.send("plan",{"tenant":tenant})[1]["generation"] == 3


CASES = (
    package_strict_atomic,
    package_receipt_across_ingress,
    package_changes_overlay_and_rollback,
    sample_binary_witness,
    sample_receipt_semantics,
    sample_bad_roster_generation,
    sample_view_cutoff_equality,
    sample_rebuild_historical_projection,
    sample_approval_from_old_generation,
    impact_compares_two_archives,
    impact_receipt_scope,
    impact_rejects_damaged_projection,
    impact_repairs_once,
    engine_deadline_preserves_review,
    impact_applied_replay,
    sample_approval_bad_witness,
    sample_approval_two_desks,
    sample_approval_replay_and_conflict,
    sample_report_matches_history,
    schedule_frozen_open,
    schedule_claim_time_and_receipt,
    schedule_return_fences_clock,
    schedule_old_delivery_replay,
    schedule_expiry_boundary,
    schedule_contended_reclaim,
    schedule_sweep_once,
    schedule_commit_checks_persisted_lease,
    engine_reconnect_atomic_commit,
    schedule_completed_delivery_replay,
    schedule_audit_order,
    patrol_daemon_wall_clock,
    patrol_single_owner,
    patrol_takeover_fences_former_owner,
    patrol_expiry_order_and_replay,
    patrol_competes_with_new_claims,
)
