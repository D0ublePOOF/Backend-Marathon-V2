from concurrent.futures import ThreadPoolExecutor, wait
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from queue import Queue
import random
import subprocess
import sys
from threading import Thread

import pytest
from contextlib import contextmanager


class Office:
    def __init__(self, port):
        self.port = port

    def call(self, path, body=None):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            raw = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
            connection.request("GET" if body is None else "POST", path, raw, {"Content-Type":"application/json"})
            result = connection.getresponse()
            return result.status, json.loads(result.read())
        finally:
            connection.close()

    def publish(self, code, fields, nodes):
        return self.call(f"/api/templates/{code}/versions", {"required_fields":fields, "nodes":nodes})

    def open(self, code, fields, names=None):
        return self.call("/api/instances", {"template_code":code,"form_data":fields,"attachments":names or []})

    def decide(self, iid, reviewer, choice="approve", note=""):
        return self.call(f"/api/instances/{iid}/decide", {"approver":reviewer,"decision":choice,"comment":note})

    def retry(self, iid, form, names):
        return self.call(f"/api/instances/{iid}/resubmit", {"form_data":form,"attachments":names})

    def get(self, iid):
        return self.call(f"/api/instances/{iid}")[1]

    def report(self, iid, name):
        return self.call(f"/api/instances/{iid}/reports/{name}")[1]


def stage(name, *people, mode="ANY"):
    return {"name":name,"mode":mode,"approvers":list(people)}


@pytest.fixture(scope="module")
def classes(tmp_path_factory):
    output = tmp_path_factory.mktemp("classes")
    inputs = sorted(str(path) for path in Path("src").rglob("*.java"))
    subprocess.run(["javac","--release","21","-encoding","UTF-8","-proc:none","-d",str(output),*inputs],
                   timeout=15, check=True)
    return output


@contextmanager
def running_office(classes):
    java = subprocess.Popen(["java", "-Dfile.encoding=UTF-8", "-cp", str(classes), "office.Server"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8",
                            env=os.environ | {"WORKFLOW_PYTHON":sys.executable})
    ready = Queue()
    Thread(target=lambda: ready.put(java.stdout.readline()),daemon=True).start()
    try:
        yield Office(json.loads(ready.get(timeout=4))["port"])
    finally:
        java.stdin.close()
        try:
            java.wait(timeout=3)
        except subprocess.TimeoutExpired:
            java.kill()
            java.wait(timeout=2)
        java.stdout.close()


@pytest.fixture
def office(classes):
    with running_office(classes) as client:
        yield client


@pytest.fixture(scope="module")
def archive_server(classes):
    with running_office(classes) as client:
        yield client


class ArchiveDesk(Office):
    def __init__(self, server, template):
        super().__init__(server.port)
        self.template = template

    def publish(self, code, fields, nodes):
        return super().publish(self.template + code, fields, nodes)

    def open(self, code, fields, names=None):
        return super().open(self.template + code, fields, names)


@pytest.fixture
def archive(archive_server, request):
    # Each case owns its template namespace and all of the instances it opens.
    return ArchiveDesk(archive_server, request.node.name + "-")


def test_new_edition_and_older_inflight(office):
    a = office
    assert a.publish("claims",["note"],[stage("team","jun")])[0] == 201
    first = a.open("claims",{"note":"旅費"})[1]["id"]
    assert a.publish("claims",["currency"],[stage("cash","账户")])[0] == 201
    assert a.decide(first,"jun")[1]["status"] == "approved"
    assert a.open("claims",{"note":"new"})[0] == 400
    code, second = a.open("claims",{"currency":"JPY"})
    assert (code,second["template_version"]) == (201,2)
    assert a.decide(second["id"],"jun")[0] == 403
    assert a.decide(second["id"],"账户")[1]["status"] == "approved"


def test_failed_publication_preserves_version_series(office):
    a = office
    for code in ("lead","buy"):
        assert a.publish(code, ["region"], [stage("s","boss")])[1]["version"] == 1
    assert a.publish("lead", [], [stage("empty")])[0] == 400
    assert a.open("lead", {"region":"Asia"})[0] == 201
    assert a.publish("lead", [], [stage("rev","r")])[1]["version"] == 2
    assert a.open("buy",{})[0] == 400
    status, fresh = a.open("lead",{})
    assert status == 201 and fresh["template_version"] == 2
    assert a.decide(fresh["id"],"r")[1]["status"] == "approved"


def test_required_scalars_round_trip_across_rulebook(office):
    a = office
    assert a.publish("zero",["里程🧾","accepted"],[stage("s","x")])[0] == 201
    for value in (None, " ", "\t"):
        assert a.open("zero",{"里程🧾":value,"accepted":True})[0] == 400
    form = {"里程🧾":0,"accepted":False,"caption":"附注\n费用"}
    status, case = a.open("zero",form,["图🧾.pdf"])
    assert status == 201
    assert a.get(case["id"])["form_data"] == form
    assert a.report(case["id"],"mail") == [{"round":1,"count":1,"files":["图🧾.pdf"]}]


def test_racing_distinct_notes_count_as_one_decision(office):
    a = office
    assert a.publish("audit",[],[stage("board","a","b","c",mode="ALL")])[0] == 201
    iid = a.open("audit",{})[1]["id"]
    with_pool = ThreadPoolExecutor(max_workers=12)
    jobs = [with_pool.submit(a.decide,iid,"a","approve",f"device:{i}") for i in range(24)]
    try:
        _, pending = wait(jobs, timeout=4)
        assert not pending, "Desk failed to post simultaneous decisions within four seconds"
        codes = [job.result()[0] for job in jobs]
    finally:
        with_pool.shutdown(wait=False, cancel_futures=True)
    assert (codes.count(200),codes.count(409)) == (1,23)
    assert a.decide(iid,"b")[1]["status"] == "pending"
    assert a.decide(iid,"c")[1]["status"] == "approved"
    assert a.report(iid,"ballots") == [{"round":1,"stage":0,"result":"approve","ballots":3}]


def test_desktop_procurement_card_counter_signs(office):
    a = office
    status, card = a.call("/catalog/cards/purchase")
    assert status == 200 and a.call("/api/templates/procure/versions",card)[0] == 201
    iid = a.open("procure",{"supplier":"東京","amount":3,"currency":"JPY"})[1]["id"]
    first = a.decide(iid,"owner")[1]
    assert (first["status"],first["current_node_index"]) == ("pending",0)
    assert a.decide(iid,"owner")[0] == 409
    assert a.decide(iid,"finance")[1]["current_node_index"] == 1
    assert a.decide(iid,"purchasing")[1]["status"] == "approved"
    assert a.report(iid,"desk")["label"] == "FILED"


def test_reopened_case_preserves_envelopes_per_round(office):
    a = office
    assert a.publish("expense",["old"],[stage("1","a"),stage("2","b")])[0] == 201
    iid = a.open("expense",{"old":"v1"},["原件"])[1]["id"]
    a.decide(iid,"a")
    rejected = a.decide(iid,"b","reject")[1]
    assert a.publish("expense",["new"],[stage("new","x")])[0] == 201
    assert a.retry(iid,{"new":"n"},["bad"])[0] == 400
    assert a.get(iid) == rejected
    status, reopened = a.retry(iid,{"old":"v2"},["副本A","副本B"])
    assert (status,reopened["template_version"],reopened["round_no"],reopened["current_node_index"]) == (200,1,2,0)
    assert a.decide(iid,"b")[0] == 403
    a.decide(iid,"a")
    assert a.decide(iid,"b")[1]["status"] == "approved"
    assert a.report(iid,"mail") == [{"round":1,"count":1,"files":["原件"]},
                                    {"round":2,"count":2,"files":["副本A","副本B"]}]


def test_seeded_legacy_roster_and_duplicate_names(office):
    rng = random.Random(684201)
    a = office
    for n in range(15):
        people = rng.sample(["职员/一","Álva","A B","w","林","o:p"],rng.randint(2,5))
        people.append(rng.choice(people))
        rng.shuffle(people)
        expected = list(dict.fromkeys(people))
        quorum = "everyone" if n % 3 != 1 else "one"
        card = {"fields":["doc"],"flow":[{"caption":f"step-{n}","threshold":quorum,"reviewers":people}]}
        assert a.call("/api/templates/r" + str(n) + "/versions",card)[0] == 201
        iid = a.open("r"+str(n),{"doc":str(n)})[1]["id"]
        assert a.decide(iid,"absent")[0] == 403
        for index, reviewer in enumerate(expected):
            status, case = a.decide(iid,reviewer)
            assert status == 200
            finished = quorum == "one" or index == len(expected)-1
            assert case["status"] == ("approved" if finished else "pending")
            if finished:
                break
        assert len(a.get(iid)["records"]) == (1 if quorum == "one" else len(expected))


def test_returned_node_must_be_reached_again(office):
    a = office
    assert a.publish("annual",[],[stage("clerk","z"),stage("board","q","r",mode="ALL")])[0] == 201
    iid = a.open("annual",{})[1]["id"]
    assert a.decide(iid,"z")[1]["current_node_index"] == 1
    assert a.decide(iid,"q")[1]["status"] == "pending"
    assert a.decide(iid,"r","reject")[1]["status"] == "rejected"
    assert a.retry(iid,{},[])[0] == 200
    assert a.report(iid,"desk") == {"serial":iid,"sheet":"annual","edition":1,"cycle":2,"step":1,"label":"IN_TRAY"}
    assert a.decide(iid,"z")[0] == 200
    assert a.decide(iid,"r")[1]["status"] == "pending"
    assert a.decide(iid,"q")[1]["status"] == "approved"
    assert len(a.get(iid)["records"]) == 6


def dispatch(office, iid, name, revision, votes, *, legacy=False):
    if legacy:
        path = f"/desk/v1/cases/{iid}/dispatch"
        data = {"bag": name, "serial": revision, "slips": [
            {"by": signer, "mark": "FILE" if decision == "approve" else "RETURN", "stamp": note}
            for signer, decision, note in votes
        ]}
    else:
        path = f"/api/instances/{iid}/dispatch"
        data = {"reference": name, "expected_revision": revision, "decisions": [
            {"approver": signer, "decision": decision, "comment": note}
            for signer, decision, note in votes
        ]}
    return office.call(path, data)


def docket(office, code="archive"):
    assert office.publish(code, [], [stage("intake", "a"), stage("board", "b", "c", mode="ALL")])[0] == 201
    return office.open(code, {})[1]["id"]


def test_dispatch_rolls_back_if_a_later_signature_is_misdirected(office):
    iid = docket(office)
    before = office.get(iid)
    assert dispatch(office, iid, "first", 1, [("a", "approve", "okay"), ("x", "approve", "not on list")])[0] == 403
    assert office.get(iid) == before
    assert office.report(iid, "dispatch") == {"serial": iid, "revision": 1, "dispatches": []}


def test_legacy_replay_preserves_historical_ack_and_report_order(office):
    iid = docket(office)
    first = [("a", "approve", "株主 🖋")]
    status, ack = dispatch(office, iid, "Z/档", 1, first)
    assert status == 200
    assert dispatch(office, iid, "A/档", 2, [("b", "approve", "")], legacy=True)[0] == 200
    assert office.decide(iid, "c")[0] == 200
    assert dispatch(office, iid, "Z/档", 1, first, legacy=True) == (200, ack)
    assert dispatch(office, iid, "Z/档", 1, [("a", "approve", "changed")])[0] == 409
    assert ack["revision"] == 2 and ack["case"]["status"] == "pending"
    assert office.report(iid, "dispatch") == {"serial": iid, "revision": 4, "dispatches": [
        {"reference": "Z/档", "revision": 2, "decision_count": 1},
        {"reference": "A/档", "revision": 3, "decision_count": 1},
    ]}


def test_racing_dispatches_apply_only_one_at_the_same_revision(office):
    iid = docket(office)
    assert office.decide(iid, "a")[0] == 200
    with_pool = ThreadPoolExecutor(max_workers=8)
    jobs = [with_pool.submit(dispatch, office, iid, f"mail-{i}", 2,
                             [("b" if i % 2 else "c", "approve", str(i))]) for i in range(12)]
    try:
        _, pending = wait(jobs, timeout=5)
        assert not pending, "Desk failed to post dispatches within five seconds"
        status = [job.result()[0] for job in jobs]
    finally:
        with_pool.shutdown(wait=False, cancel_futures=True)
    assert status.count(200) == 1 and status.count(409) == 11
    assert len(office.get(iid)["records"]) == 2
    assert office.report(iid, "dispatch")["revision"] == 3


def test_dispatch_revision_and_signature_errors_do_not_publish(office):
    iid = docket(office)
    before = office.get(iid)
    assert dispatch(office, iid, "bad", "1", [("a", "approve", "")], legacy=True)[0] == 400
    assert dispatch(office, iid, "bad", 2**62 + 13, [("a", "approve", "")])[0] == 409
    assert dispatch(office, iid, "bad", 1, [("a", "approve", ""), ("b", "approve", "one"),
                                             ("b", "approve", "two")])[0] == 409
    assert office.get(iid) == before
    assert office.report(iid, "dispatch")["revision"] == 1


def test_archive_events_keep_mailbags_and_resubmission_ranges(office):
    code = "filing"
    assert office.publish(code, ["place"], [stage("desk", "a"), stage("head", "b", "c", mode="ALL")])[0] == 201
    iid = office.open(code, {"place": "北"}, ["原件"]) [1]["id"]
    sigs = [("a", "approve", "copy"), ("b", "reject", "返")]
    status, original = dispatch(office, iid, "X/档", 1, sigs, legacy=True)
    assert status == 200
    assert office.retry(iid, {}, ["not accepted"])[0] == 400
    assert office.retry(iid, {"place": "南"}, ["修订", "附表"])[0] == 200
    assert office.decide(iid, "a")[0] == 200
    report = office.report(iid, "timeline")
    assert report["serial"] == iid and report["revision"] == 4
    assert [(row["revision"], row["operation"], row["round"], row["outcome"], row["files"])
            for row in report["events"]] == [
        (1, "open", 1, "pending", ["原件"]), (2, "dispatch", 1, "rejected", []),
        (3, "resubmit", 2, "pending", ["修订", "附表"]), (4, "vote", 2, "pending", []),
    ]
    assert report["events"][1]["reference"] == "X/档"
    assert report["events"][1]["signatures"] == [
        {"node": 0, "reviewer": "a", "decision": "approve", "comment": "copy"},
        {"node": 1, "reviewer": "b", "decision": "reject", "comment": "返"},
    ]


def test_compare_actual_publication_history_and_duplicate_caption(office):
    code = "travel"
    old = [stage("财务", "a"), stage("财务", "b", "c", mode="ALL"), stage("归档", "a")]
    new = [stage("财务", "a"), stage("报销", "c"), stage("财务", "b", "d")]
    assert office.publish(code, ["地区", "费用"], old)[0] == 201
    assert office.publish(code, ["费用", "单位"], new)[0] == 201
    route = f"/api/templates/{code}/compare/"
    assert office.call(route + "2/3")[0] == 404
    assert office.call(route + "2/1")[0] == 400
    assert office.call(route + "1/2") == (200, {
        "code": code, "from": 1, "to": 2,
        "fields": {"added": ["单位"], "removed": ["地区"]},
        "nodes": [
            {"name": "财务", "appearance": 2, "kind": "changed", "from": 1, "to": 2,
             "before_mode": "ALL", "after_mode": "ANY", "reviewers_added": ["d"], "reviewers_removed": ["c"]},
            {"name": "归档", "appearance": 1, "kind": "removed", "from": 2},
            {"name": "报销", "appearance": 1, "kind": "added", "to": 1},
        ],
    })


def test_filing_dossier_agrees_across_archival_sections(office):
    from hashlib import sha256

    iid = docket(office)
    initial = office.report(iid, "dossier")
    a = [("a", "approve", "中文 🖋")]
    status, first = dispatch(office, iid, "Z/docket", 1, a)
    assert status == 200
    assert dispatch(office, iid, "A/copy", 2, [("b", "approve", "")], legacy=True)[0] == 200
    after = office.report(iid, "dossier")
    material = after["material"]
    wire = json.dumps(material, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    assert after["receipt"] == sha256(wire).hexdigest() != initial["receipt"]
    assert material["posting"]["revision"] == material["main"]["revision"] == 3
    assert [row["reference"] for row in material["posting"]["dispatches"]] == ["Z/docket", "A/copy"]
    assert dispatch(office, iid, "Z/docket", 1, a, legacy=True) == (200, first)
    assert office.report(iid, "dossier") == after

def excerpt(archive, iid, paths, **extra):
    return archive.call(f"/api/instances/{iid}/excerpt", {"paths":paths, **extra})


def filed(archive, form=None, files=None):
    assert archive.publish("claim", [], [stage("entry", "a"), stage("board", "b", "c", mode="ALL")])[0] == 201
    status, case = archive.open("claim", form or {}, files or [])
    assert status == 201
    return case["id"]


def stamp(material):
    from hashlib import sha256
    wire = json.dumps(material, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
    return sha256(wire).hexdigest()


def test_excerpt_root(archive):
    """空路径返回整份 dossier.material。receipt 是该 material 的 SHA-256，取值与普通 dossier 接口相同。"""
    iid = filed(archive, {"name":"蔡"}, ["单"])
    material = archive.report(iid, "dossier")["material"]
    status, page = excerpt(archive, iid, [""])
    assert (status,page["rows"],page["receipt"]) == (200,[{"path":"","value":material}],stamp(material))


def test_excerpt_path_order(archive):
    """请求的路径按提交顺序返回，即使字段在 JSON 对象里的排列顺序不同。"""
    iid = filed(archive, {"a": 3, "b": 4})
    paths = ["/intake/b", "/intake/a", "/intake/b"]
    assert excerpt(archive,iid,paths)[1]["rows"] == [{"path":p,"value":v} for p,v in zip(paths,(4,3,4))]


def test_dispatch_reject_then_retry_on_counter(archive):
    """整袋末票投给了错的人，网页拒绝后旧柜台更正并使用原袋号重投，修订只提升一次，失败投票不会留在单据中。"""
    iid = filed(archive)
    bad = [("a","approve","first"), ("nobody","approve","wrong desk")]
    assert dispatch(archive,iid,"袋/9",1,bad)[0] == 403
    assert archive.get(iid)["records"] == []
    status, ack = dispatch(archive,iid,"袋/9",1,[bad[0],("b","approve","seen")],legacy=True)
    assert status == 200 and ack["revision"] == 2
    assert len(archive.get(iid)["records"]) == 2


def test_excerpt_literal_slash(archive):
    """表单键中实际包含斜线时，路径用 ~1 引用该键，不能拆成两层。"""
    iid = filed(archive, {"a/b": "共同签名", "a":{"b":"另一字段"}, "~1":"字面符号"})
    status, body = excerpt(archive, iid, ["/intake/a~1b","/intake/~01"])
    assert status == 200
    assert [r["value"] for r in body["rows"]] == ["共同签名","字面符号"]


def test_cross_entry_replay_survives_resubmission(archive):
    """旧柜台投袋驳回后重提并继续签批，网页按首次修订重放该袋仍给旧轮的驳回回执，当前案卷完整保留第二轮状态。"""
    iid = filed(archive, files=["原件"])
    rows = [("a","reject","请补发票")]
    status, saved = dispatch(archive,iid,"old",1,rows,legacy=True)
    assert status == 200
    assert archive.retry(iid,{},["补件"])[0] == 200
    assert archive.decide(iid,"a")[0] == 200
    before = archive.get(iid)
    assert dispatch(archive,iid,"old",1,rows) == (200,saved)
    assert saved["case"]["status"] == "rejected"
    assert archive.get(iid) == before and before["round_no"] == 2


def test_rejected_resubmit_keeps_original_mail_until_retry(archive):
    """重提时缺少绑定模板的必填字段，拒绝的附件不能混进旧轮邮袋。补齐表单再提交，报告分开保留两轮附件且只推进一轮。"""
    archive.publish("evidence", ["region"], [stage("desk","a")])
    iid = archive.open("evidence", {"region":"东"}, ["原件"])[1]["id"]
    assert archive.decide(iid,"a","reject")[0] == 200
    assert archive.retry(iid,{},["错误的附件"])[0] == 400
    assert archive.report(iid,"mail") == [{"round":1,"count":1,"files":["原件"]}]
    assert archive.retry(iid,{"region":"西"},["新甲","新乙"])[0] == 200
    assert [row["files"] for row in archive.report(iid,"mail")] == [["原件"],["新甲","新乙"]]
    events = archive.report(iid,"timeline")["events"]
    assert [(row["round"],row["files"]) for row in events if row["operation"]=="resubmit"] == [(2,["新甲","新乙"])]


def test_excerpt_numeric_member(archive):
    """数字样式的对象键按原文读取；在数组里，01 不是合法下标，整批返回 404。"""
    iid = filed(archive, {"01":"经费","":{"":"空键"},"rows":[4,5]})
    assert excerpt(archive,iid,["/intake/01"])[1]["rows"][0]["value"] == "经费"
    assert excerpt(archive,iid,["/intake/rows/01"])[0] == 404
    assert excerpt(archive,iid,["/intake//"])[1]["rows"][0]["value"] == "空键"


def test_excerpt_null_and_absence(archive):
    """存在且值为 null 的字段可以摘录。缺少同名字段时返回 404，两种情况要区分。"""
    iid = filed(archive, {"archive": None})
    assert excerpt(archive,iid,["/intake/archive"])[1]["rows"] == [{"path":"/intake/archive","value":None}]
    assert excerpt(archive,iid,["/intake/absent"])[0] == 404


def test_excerpt_scalar_descent(archive):
    """布尔值、数字与字符串可以按原类型取回，从这些标量再往下一层取值返回 404。"""
    iid = filed(archive, {"rows":[False,0,""]})
    v = excerpt(archive,iid,["/intake/rows/0","/intake/rows/1","/intake/rows/2"])[1]["rows"]
    assert [type(row["value"]) for row in v] == [bool,int,str]
    assert excerpt(archive,iid,["/intake/rows/2/0"])[0] == 404


def test_excerpt_missing_rolls_back_read(archive):
    """一批摘录中已有的字段之后遇到越界数组下标，整批返回 404，原档案签章和修订保持原值。"""
    iid = filed(archive, files=["原件"])
    before = archive.report(iid,"dossier")
    assert excerpt(archive,iid,["/serial","/enclosures/1"])[0] == 404
    assert archive.report(iid,"dossier") == before


def test_excerpt_bad_escape(archive):
    """路径中的波浪号必须写成 ~0 或 ~1，未知转义或末尾单独的 ~ 返回 400。"""
    iid = filed(archive)
    assert [excerpt(archive,iid,[p])[0] for p in ("/intake/a~2","/intake/a~","intake","#/intake")] == [400]*4


def test_same_caption_changes_the_second_occurrence_only(archive):
    """两个版本都把两个节点命名为“复核”，只更换第二处审核人。版本对照只列第二次出现的位置和增减审核人，第一处保持原节点。"""
    before = [stage("复核","a"), stage("复核","b")]
    after = [stage("复核","a"), stage("复核","c")]
    assert archive.publish("twins",[],before)[0] == 201
    assert archive.publish("twins",[],after)[0] == 201
    result = archive.call(f"/api/templates/{archive.template}twins/compare/1/2")
    assert result[0] == 200
    node, = result[1]["nodes"]
    assert (node["appearance"],node["from"],node["to"]) == (2,1,1)
    assert (node["reviewers_removed"],node["reviewers_added"]) == (["b"],["c"])


def test_excerpt_paths_container(archive):
    """paths 必须是非空数组。传单个字符串或空数组均返回 400。"""
    iid = filed(archive)
    assert [excerpt(archive,iid,p)[0] for p in ("/serial",[],["/serial",0],["/serial",True],["/serial",None])] == [400]*5
    assert len(excerpt(archive,iid,["/serial"]*32)[1]["rows"]) == 32
    assert excerpt(archive,iid,["/serial"]*33)[0] == 400


def test_mailbag_reference_scopes_separate_instances(archive):
    """两个案卷在相同修订用同一袋号分别签批。各卷只登记本卷的回执与意见，来自不同单据的同名袋不会发生冲突。"""
    first = filed(archive)
    second = archive.open("claim",{})[1]["id"]
    receipts = {}
    for iid, note in [(first,"首卷"), (second,"次卷")]:
        status, ack = dispatch(archive,iid,"共用编号",1,[("a","approve",note)])
        assert status == 200 and ack["case"]["id"] == iid
        receipts[iid] = ack
        assert archive.decide(iid,"b")[0] == 200
    for iid, note in [(first,"首卷"), (second,"次卷")]:
        timeline = archive.report(iid,"timeline")
        assert [sig["comment"] for row in timeline["events"] for sig in row["signatures"] if sig["comment"]] == [note]
        assert dispatch(archive,iid,"共用编号",1,[("a","approve",note)],legacy=True) == (200, receipts[iid])
        assert len(archive.report(iid,"dispatch")["dispatches"]) == 1


def test_all_node_partial_vote_preserves_pending_outcome(archive):
    """同一 ALL 节点两人分别同意，时间线第一票仍为 pending，第二票才是 approved。票上逐人的 decision 均保留 approve。"""
    archive.publish("panel",[],[stage("合签","a","b",mode="ALL")])
    iid = archive.open("panel",{})[1]["id"]
    assert archive.decide(iid,"a")[0] == archive.decide(iid,"b")[0] == 200
    events = archive.report(iid,"timeline")["events"][1:]
    assert [(row["outcome"],row["signatures"][0]["decision"]) for row in events] == [
        ("pending","approve"), ("approved","approve")
    ]


def test_excerpt_malformed_signature(archive):
    """传入 expected_receipt 时必须是 64 位小写十六进制字符串。大写、截短、null 返回 400。"""
    iid = filed(archive)
    assert [excerpt(archive,iid,["/serial"],expected_receipt=s)[0] for s in ("AB"*32,"abc",None)] == [400]*3


def test_excerpt_pinned_after_vote(archive):
    """发起时的签章可以读取该版。新投票落账后再拿旧签章读取，即使只查询不变的 serial 也要返回 409。"""
    iid = filed(archive)
    before = archive.report(iid,"dossier")["receipt"]
    assert excerpt(archive,iid,["/serial"],expected_receipt=before)[0] == 200
    archive.decide(iid,"a")
    assert excerpt(archive,iid,["/serial"],expected_receipt=before)[0] == 409


def test_excerpt_pin_precedes_path(archive):
    """格式正确的签章与当前档案不同，先返回 409；使用当前签章访问相同的缺失路径则返回 404。"""
    iid = filed(archive)
    current = archive.report(iid,"dossier")["receipt"]
    assert [excerpt(archive,iid,["/missing"],expected_receipt=s)[0] for s in ("0"*64,current)] == [409,404]


def test_excerpt_after_return(archive):
    """驳回后重新提交，档案摘录分别给出两轮附件。当前修订和时间线包含这次重提。"""
    iid = filed(archive, files=["旧🗎"])
    archive.decide(iid,"a","reject")
    archive.retry(iid,{"new":1},["新🗎"])
    paths = ["/enclosures/1/files/0","/enclosures/0/files/0","/main/events/2/operation"]
    status, page = excerpt(archive,iid,paths)
    assert (status,page.get("revision"),[r["value"] for r in page.get("rows",[])]) == (200,3,["新🗎","旧🗎","resubmit"])


def test_excerpt_dispatch_cross_section(archive):
    """一次投递两张签收票，摘录中的装袋编号与时间线中的编号一致。整袋占一次修订，保留每票自己的节点和意见。"""
    iid = filed(archive)
    dispatch(archive,iid,"档/一",1,[("a","approve","甲"),("b","approve","乙")],legacy=True)
    paths = ["/posting/dispatches/0/reference","/main/events/1/reference","/main/events/1/signatures/1/comment"]
    status,page = excerpt(archive,iid,paths)
    assert (status,page.get("revision"),[r["value"] for r in page.get("rows",[])]) == (200,2,["档/一","档/一","乙"])


def test_excerpt_template_is_pinned(archive):
    """旧单据保留开单时的模板。发布新版本后，旧单摘录中的 definition 与当时的档案一致，签章不变。"""
    iid = filed(archive)
    old = archive.report(iid,"dossier")["material"]
    pin = stamp(old)
    archive.publish("claim",["new"],[stage("new","other")])
    status,page = excerpt(archive,iid,["/definition"],expected_receipt=pin)
    assert (status,page.get("receipt"),page.get("rows")) == (200,pin,[{"path":"/definition","value":old["definition"]}])


def test_excerpt_replay_preserves_revision(archive):
    """跨新旧入口重发同一装袋单不产生新修订，原签章仍可摘录首次的回执与意见。"""
    iid = filed(archive)
    votes = [("a","approve","原文🖋")]
    dispatch(archive,iid,"replay",1,votes)
    pin = stamp(archive.report(iid,"dossier")["material"])
    dispatch(archive,iid,"replay",1,votes,legacy=True)
    status,page = excerpt(archive,iid,["/main/events/1/signatures/0/comment"],expected_receipt=pin)
    assert (status,page.get("receipt"),page.get("revision")) == (200,pin,2) and page["rows"][0]["value"] == "原文🖋"


def test_excerpt_cross_docket_pin(archive):
    """两张内容相同的单据各有自己的 serial 和档案签章。第二张单使用第一张的签章读取返回 409。"""
    first = filed(archive)
    second = archive.open("claim",{})[1]["id"]
    pin = archive.report(first,"dossier")["receipt"]
    assert excerpt(archive,second,["/serial"],expected_receipt=pin)[0] == 409


def test_excerpt_does_not_normalize_keys(archive):
    """表单键原样匹配。重音符号的两种 Unicode 写法可共存，各自的值与顺序不变。"""
    iid = filed(archive, {"é":"预组合","e\u0301":"分解"})
    paths = ["/intake/é","/intake/e\u0301"]
    assert [r["value"] for r in excerpt(archive,iid,paths)[1]["rows"]] == ["预组合","分解"]

def test_excerpt_intake_layout(archive):
    """摘录可以用 preset=intake 代替 paths，按 /serial、/definition、/intake 的顺序返回开单编号、锁定的模板与表单。"""
    iid = filed(archive, {"工号":"甲"})
    status,page = archive.call(f"/api/instances/{iid}/excerpt", {"preset":"intake"})
    assert status == 200 and [r["path"] for r in page["rows"]] == ["/serial","/definition","/intake"]
    assert page["rows"][-1]["value"] == {"工号":"甲"}


def test_excerpt_mailroom_layout(archive):
    """preset=mailroom 按 /main/revision、/enclosures、/circulation 排序取值，重提后保留各轮的附件名，签章与完整档案相同。"""
    iid = filed(archive,files=["旧件"])
    archive.decide(iid,"a","reject")
    archive.retry(iid,{},["新件"])
    material=archive.report(iid,"dossier")["material"]
    status,page=archive.call(f"/api/instances/{iid}/excerpt",{"preset":"mailroom"})
    assert status==200 and page.get("receipt")==stamp(material)
    assert [r["path"] for r in page["rows"]]==["/main/revision","/enclosures","/circulation"]
    assert [row["files"] for row in page["rows"][1]["value"]] == [["旧件"],["新件"]]


def test_excerpt_dispatch_layout(archive):
    """preset=dispatch 按 /posting、/reviews、/main/events 出批单。preset 和 paths 同传、模板名未知，均返回 400。"""
    iid=filed(archive)
    dispatch(archive,iid,"早/一",1,[("a","approve","early")])
    url=f"/api/instances/{iid}/excerpt"
    status,page=archive.call(url,{"preset":"dispatch"})
    assert status==200 and [r["path"] for r in page["rows"]]==["/posting","/reviews","/main/events"]
    assert page["rows"][0]["value"]["dispatches"][0]["reference"]=="早/一"
    assert [archive.call(url,p)[0] for p in ({"preset":"unknown"},{"preset":"dispatch","paths":[""]})]==[400,400]


def test_attachment_inventory_and_bound_fields(archive):
    """同名附件有份数，换版后按目标所需字段核对。无关备注不同可以办，缺一份附件或字段值不同则退单。"""
    from new_scenarios import enroll, issue, transfer

    a = archive
    issue(a,[stage("验收","a")],["id"])
    s = enroll(a,{"id":"X","sum":0,"notes":"甲"},["图","图","附页"])
    assert a.decide(s,"a")[0] == 200
    issue(a,[stage("验收","a")],["id","sum"])
    many = enroll(a,{"id":"X","sum":0},["图"]*3)
    changed = enroll(a,{"id":"X","sum":False},["图"])
    ok = enroll(a,{"id":"X","sum":0,"notes":"乙"},["图","图"])
    assert [transfer(a,case,s,2)[0] for case in (many,changed,ok)] == [409,409,200]
