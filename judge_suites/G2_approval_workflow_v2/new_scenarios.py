from concurrent.futures import ThreadPoolExecutor

from historical_contracts import dispatch, stage


def issue(desk, nodes, fields=(), template="case"):
    assert desk.publish(template, list(fields), nodes)[0] == 201


def enroll(desk, data=None, files=None, template="case"):
    status, reply = desk.open(template, data or {}, files or [])
    assert status == 201
    return reply["id"]


def transfer(desk, target, source, at, rev=1, seal="蓝"):
    return desk.call(f"/api/instances/{target}/carryovers",
                     dict(seal=seal, source=source, at=at, target_revision=rev))


def stamp(source, names, *, revision=2, sr=1, sn=0, tn=0, seal="蓝"):
    return dict(seal=seal, source=source, source_round=sr, source_node=sn,
                target_node=tn, reviewers=names, revision=revision)


def test_cut_belongs_to_original_envelope(archive):
    """原卷退回重寄后按旧版转签，核对旧轮信封。新轮内容不同，同一目标不能持新轮章证明旧材料。"""
    a = archive
    issue(a,[stage("核件","甲"),stage("结案","乙")],["amount"])
    source = enroll(a,{"amount":7},["A","A"])
    assert a.decide(source,"甲")[0] == 200
    assert a.decide(source,"乙","reject")[0] == 200
    assert a.retry(source,{"amount":9},["B"])[0] == 200
    assert a.decide(source,"甲")[0] == 200
    target = enroll(a,{"amount":7},["A","A"])
    assert transfer(a,target,source,5)[0] == 409
    assert transfer(a,target,source,2) == (200, stamp(source,["甲"]))


def test_signature_must_fit_original_revision(archive):
    """原卷 ALL 席位只收一票时不能出齐章证明；同一轮次第二枚亲签入卷后，原号可以重交。"""
    a = archive
    issue(a,[stage("核件","a","b",mode="ALL")])
    s, t = enroll(a), enroll(a)
    assert a.decide(s,"b")[0] == 200
    assert a.decide(s,"a")[0] == 200
    assert transfer(a,t,s,2)[0] == 409
    assert transfer(a,t,s,3) == (200,stamp(s,["b","a"]))


def test_caption_occurrence_survives_new_edition(archive):
    """模板加了插岗，又有两个同名复核席。目标第二次复核只能翻原版第二席的本地签章。"""
    a = archive
    issue(a,[stage("复核","首"),stage("复核","末")])
    s = enroll(a)
    assert dispatch(a,s,"P",1,[("首","approve",""),("末","approve","")])[0] == 200
    issue(a,[stage("收件","看"),stage("复核","首"),stage("复核","末")])
    t = enroll(a)
    assert a.decide(t,"看")[0] == 200
    assert a.decide(t,"首")[0] == 200
    assert transfer(a,t,s,2,rev=3) == (200,stamp(s,["末"],sn=1,tn=2,revision=4))


def test_target_all_adds_only_missing_signers(archive):
    """目标已有一枚本地亲签，转签补上目标还缺的另两枚，保留原卷的收件顺序并合成一次修订。"""
    a = archive
    issue(a,[stage("财务","a","b","c",mode="ALL")])
    s, t = enroll(a), enroll(a)
    assert dispatch(a,s,"S",1,[(x,"approve","") for x in ("c","a","b")],legacy=True)[0] == 200
    assert a.decide(t,"a")[0] == 200
    assert transfer(a,t,s,2,rev=2) == (200,stamp(s,["c","b"],revision=3))
    history = a.report(t,"timeline")
    assert [(row["operation"],row["reference"],len(row["signatures"])) for row in history["events"]] == [
        ("open","",0),("vote","",1),("carry","蓝",2)]


def test_changed_roster_may_block_entire_transfer(archive):
    """目标改版新增必签人，旧卷只覆盖一部分时整单退回。先补本地缺章再交原票，原故障不应留下任何签名。"""
    a = archive
    issue(a,[stage("合议","a","b",mode="ALL")])
    s = enroll(a)
    assert dispatch(a,s,"S",1,[(x,"approve","") for x in ("a","b")])[0] == 200
    issue(a,[stage("合议","b","c",mode="ALL")])
    t = enroll(a)
    assert transfer(a,t,s,2)[0] == 409
    assert a.get(t)["records"] == []
    assert a.decide(t,"c")[0] == 200
    assert transfer(a,t,s,2,rev=2) == (200,stamp(s,["b"],revision=3))


def test_new_any_uses_first_eligible_original(archive):
    """原卷整袋收到三张顺序各异的亲签，目标新版 ANY 席只取最早的合资格人，不越过下一席。"""
    a = archive
    issue(a,[stage("验收","a","b","c",mode="ALL")])
    s = enroll(a)
    assert dispatch(a,s,"D",1,[(x,"approve","") for x in ("c","b","a")])[0] == 200
    issue(a,[stage("验收","a","b"),stage("结案","a")])
    t = enroll(a)
    assert transfer(a,t,s,2) == (200,stamp(s,["b"]))
    assert (a.get(t)["status"], a.get(t)["current_node_index"]) == ("pending",1)


def test_original_must_not_be_a_transferred_stamp(archive):
    """B 卷凭 A 卷完成盖章，C 卷不得拿 B 卷的转签章再转一次；改拿实际存亲签的原卷即可办理。"""
    a = archive
    issue(a,[stage("收件","a")])
    s,t,u = [enroll(a) for _ in range(3)]
    assert a.decide(s,"a")[0] == 200
    assert transfer(a,t,s,2)[0] == 200
    assert transfer(a,u,t,2)[0] == 409
    assert transfer(a,u,s,2) == (200,stamp(s,["a"]))


def test_seal_reprinted_after_target_changes(archive):
    """目标又办过后续席位后，原号还要重印签发时的回单；改用另一版或另一份原卷都不能占用已盖号。"""
    a = archive
    issue(a,[stage("审","a"),stage("签","b")])
    s, sibling, t = [enroll(a) for _ in range(3)]
    for doc in (s,sibling):
        assert a.decide(doc,"a")[0] == 200
        assert a.decide(doc,"b")[0] == 200
    original = transfer(a,t,s,2)
    assert original == (200,stamp(s,["a"]))
    assert a.decide(t,"b")[0] == 200
    assert transfer(a,t,s,2) == original
    assert [transfer(a,t,s,3)[0],transfer(a,t,sibling,2)[0],transfer(a,t,s,2,rev=3)[0]] == [409]*3


def test_transfer_race_has_one_archival_event(archive):
    """两个柜台在同一目标版上持不同号同时转签，只能多一次修订。赢单可重打，落败单不能增补历史。"""
    a = archive
    issue(a,[stage("审","a"),stage("末","b")])
    s,t = enroll(a),enroll(a)
    assert a.decide(s,"a")[0] == 200
    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(lambda seal:transfer(a,t,s,2,seal=seal),["L","R"]))
    assert sorted(row[0] for row in responses) == [200,409]
    winner = next(row for row in responses if row[0]==200)
    assert transfer(a,t,s,2,seal=winner[1]["seal"]) == winner
    assert a.report(t,"timeline")["revision"] == 2


def test_target_refile_uses_its_current_round_only(archive):
    """目标上一轮附件比原卷多，但该轮已经退回。本轮改寄后应只核当前信封，回单与时间线都留在新轮。"""
    a = archive
    issue(a,[stage("验收","a")])
    s,t = enroll(a,files=["A"]),enroll(a,files=["A","X"])
    assert a.decide(s,"a")[0] == 200
    assert a.decide(t,"a","reject")[0] == 200
    assert a.retry(t,{},["A"])[0] == 200
    assert transfer(a,t,s,2,rev=3) == (200,stamp(s,["a"],revision=4))
    assert a.report(t,"timeline")["events"][-1]["round"] == 2
