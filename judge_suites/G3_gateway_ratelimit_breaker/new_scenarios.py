from concurrent.futures import ThreadPoolExecutor

from historical_contracts import clock, counts, hit, traffic, wait_held


def entry(api, action, data=None, *, old=False, who="Shift", status=200, hold=None):
    headers = {"x-customer" if old else "x-api-key":who, "x-fixture-code":str(status)}
    if hold:
        headers["x-fixture-ticket"] = hold
    prefix = "/legacy" if old else "/gateway"
    return api("GET" if data is None else "POST", prefix+"/spool/"+action, data, headers=headers)


def store(api, ref, rows=(("light",1),), *, start=0, end=10000, after=None, old=False, who="Shift"):
    if old:
        routes = {"light":"/legacy/ping", "labels":"/legacy/label-roll", "export":"/legacy/export"}
        body = {"ticket":ref,"from":start,"to":end,"entries":[{"route":routes.get(s,s),"copies":n} for s,n in rows]}
        if after is not None:
            body["bundles"] = after
    else:
        body = {"job":ref,"open":start,"close":end,"items":[{"service":s,"quantity":n} for s,n in rows]}
        if after is not None:
            body["requires"] = after
    return entry(api,"deposit",body,old=old,who=who)


def pull(api, sheet, budget, **options):
    return entry(api,"run",{"sheet":sheet,"budget":budget},**options)


def view(api, ref, **options):
    return entry(api,"jobs/"+ref,**options)[1]


def void(api, ref, **options):
    return entry(api,"void",{"job":ref},**options)


def ticket(ref, total, delivered=0, billed=0, state="queued", desk="web"):
    return dict(job=ref, desk=desk, total=total, delivered=delivered, billed=billed, state=state)


def receipt(sheet,job,offset,units,codes,state="done",desk="web"):
    return dict(sheet=sheet,job=job,desk=desk,offset=offset,count=len(codes),units=units,codes=codes,state=state)


def test_deposit_tariff_crosses_shift_and_station(api):
    """签约客户在印刷柜存单，跨过费率生效窗才在网页领印。额度和班报仍认原柜封存的逐份标价。"""
    after_year = 1798761600000
    clock(api,after_year-1)
    assert store(api,"guide",[("labels",2)],end=after_year+2000,old=True,who="Office")[0] == 200
    clock(api,after_year)
    actual = pull(api,"run",6,who="Office")
    assert actual == (200,receipt("run","guide",0,6,[200,200],desk="print"))
    assert counts(traffic(api,"print")[-1],"admitted","units","copies") == (1,6,2)
    assert counts(traffic(api,"web")[-1],"admitted","units","copies") == (0,0,0)


def test_counterfoil_replays_canonical_predecessor_sets(api):
    """同一活件在两柜分别使用旧服务名、乱序和重复的可替代先件组补打，返回原存单；改先件则有单号冲突。"""
    for name in ("a","b","c"):
        assert store(api,name)[0] == 200
    first = store(api,"x",[("labels",2)],after=[["a","b"],["c"]],old=True)
    assert first == (200,ticket("x",2,desk="print"))
    assert void(api,"x")[0] == 200
    assert store(api,"x",[("labels",2)],after=[["c"],["b","a","a"],["c"]]) == first
    assert store(api,"x",[("labels",2)],after=[["a"],["c"]])[0] == 409


def test_first_ready_job_uses_deadline_then_filing_order(api):
    """最急的两件分别因工作量和开窗时间领不了，下一对同截止活件由先收的先印。重新开足预算后能领回之前那件。"""
    assert store(api,"costly",[("export",1)],end=20)[0] == 200
    assert store(api,"future",start=5,end=15)[0] == 200
    assert store(api,"late",end=80)[0] == 200
    assert store(api,"first",end=40)[0] == 200
    assert store(api,"second",end=40)[0] == 200
    selected = [pull(api,"a",1)[1].get("job"),pull(api,"b",1)[1].get("job"),pull(api,"c",5)[1].get("job")]
    assert selected == ["first","second","costly"]
    clock(api,5)
    assert pull(api,"d",1)[1].get("job") == "future"


def test_partial_print_resumes_across_row_boundaries(api):
    """活件中间有昂贵的一份，领印只取连续前缀。另一柜接着领时从上一次实际送出的份数开始，可在一行中间停下。"""
    assert store(api,"sheet",[("light",1),("export",1),("labels",2),("light",1)])[0] == 200
    assert pull(api,"P",4) == (200,receipt("P","sheet",0,1,[200],"partial"))
    assert pull(api,"Q",7,old=True) == (200,receipt("Q","sheet",1,7,[200,200],"partial"))
    assert void(api,"sheet")[0] == 409
    clock(api,1000)
    assert pull(api,"R",3) == (200,receipt("R","sheet",3,3,[200,200]))
    assert view(api,"sheet") == ticket("sheet",5,5,11,"done")


def test_refused_segment_does_not_spend_or_own_run_number(api):
    """柜台已耗用普通批印额度，无法领走排好的整段。拒单不改活件，额度恢复后同一调度号能领齐那一段。"""
    assert hit(api,"/proxy/export","Shift") == 200
    assert store(api,"bound",[("export",2)])[0] == 200
    assert pull(api,"P",10) == (429,{"error":"QUOTA","retryAfterMs":1000})
    assert view(api,"bound") == ticket("bound",2)
    assert api("GET","/control")[1]["visits"] == 1
    clock(api,1000)
    assert pull(api,"P",10) == (200,receipt("P","bound",0,10,[200,200]))
    assert hit(api,"/proxy/light","Shift") == 429


def test_substitute_slips_release_each_required_group(api):
    """可替代先件里一个已撤，一个已印；另一必备组仍未齐时不能领后件。补齐后优先领快到期的后件。"""
    assert store(api,"a",end=60)[0] == 200
    assert store(api,"b",end=10)[0] == 200
    assert store(api,"c",start=3,end=30)[0] == 200
    assert store(api,"last",end=8,after=[["a","b"],["c"]])[0] == 200
    assert void(api,"a")[0] == 200
    assert pull(api,"one",1)[1].get("job") == "b"
    assert pull(api,"reserve",1) == (200,{"sheet":"reserve","idle":True})
    clock(api,3)
    assert pull(api,"reserve",1)[1].get("job") == "c"
    assert pull(api,"three",1)[1].get("job") == "last"


def test_lost_receipt_propagates_through_delivery_chain(api):
    """取消一份备选时活件还能等另一票。后一票过期后，接连依赖的两层活件都要记 stranded，先前的终态原样可查。"""
    assert store(api,"a",end=3)[0] == 200
    assert store(api,"b",end=6)[0] == 200
    assert store(api,"parent",after=[["a","b"]])[0] == 200
    assert store(api,"child",after=[["parent"]])[0] == 200
    assert void(api,"a")[0] == 200
    assert view(api,"parent")["state"] == "queued"
    clock(api,6)
    actual = {name:view(api,name)["state"] for name in ("child","parent","b","a")}
    assert actual == {"child":"stranded","parent":"stranded","b":"expired","a":"void"}


def test_busy_spool_reprints_only_one_delivery(api):
    """印机持有在途回执时，同号同预算等待原件，不同号不能再取。读活件和班报均不能提前把在途份额算成已交付。"""
    assert store(api,"held")[0] == 200
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(pull,api,"S",1,hold="platen")
        try:
            wait_held(api,"platen")
            second = pool.submit(pull,api,"S",1)
            assert view(api,"held") == ticket("held",1,state="running")
            assert pull(api,"T",1)[0] == 409
            assert counts(traffic(api)[-1],"units","copies") == (0,0)
            clock(api,1000)
        finally:
            api("POST","/control",{"release":"platen"})
        assert first.result(timeout=2) == second.result(timeout=2) == (200,receipt("S","held",0,1,[200]))
    assert [counts(row,"admitted","units") for row in traffic(api,buckets=2)] == [(0,0),(1,1)]
    assert api("GET","/control")[1]["visits"] == 1


def test_business_return_is_charged_without_infrastructure_fault(api):
    """印机退回 4xx 时，已送份额仍记在原柜的班次，余份不再领，业务票记失败；上游故障计数保持原值。"""
    assert store(api,"bad",[("light",3)],old=True)[0] == 200
    assert store(api,"child",after=[["bad"]])[0] == 200
    result = pull(api,"x",2,status=422)
    assert result == (200,receipt("x","bad",0,2,[422,422],"failed","print"))
    assert view(api,"bad") == ticket("bad",3,2,2,"failed","print")
    assert view(api,"child")["state"] == "stranded"
    assert counts(traffic(api,"print")[-1],"copies","units","failures") == (2,2,0)


def test_segment_settled_after_closing_keeps_delivered_prefix(api):
    """只够送出活件的一部分，等印机回执时过了收工线。已入机的照常结账，余件过期，同号重印仍拿同一张回单。"""
    assert store(api,"tail",[("labels",2)],end=4)[0] == 200
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(pull,api,"L",2,hold="last")
        try:
            wait_held(api,"last")
            clock(api,4)
            assert view(api,"tail")["state"] == "running"
        finally:
            api("POST","/control",{"release":"last"})
        original = future.result(timeout=2)
    assert original == (200,receipt("L","tail",0,2,[200],"expired"))
    assert view(api,"tail") == ticket("tail",2,1,2,"expired")
    assert pull(api,"L",2,old=True) == original
    assert pull(api,"L",3)[0] == 409


def test_recovery_period_does_not_consume_offline_order(api):
    """普通交付导致印机暂时冷却，离线领件与它共享该状态。冷却期间收到的调度单可以原号重领，活件只送一次。"""
    assert hit(api,who="x",status=503) == 503
    assert hit(api,who="y",status=503) == 503
    assert store(api,"warm")[0] == 200
    assert pull(api,"S",1) == (503,{"error":"COOLDOWN"})
    assert view(api,"warm") == ticket("warm",1)
    clock(api,50)
    assert pull(api,"S",1) == (200,receipt("S","warm",0,1,[200]))
    assert api("GET","/control")[1]["visits"] == 3


def test_book_scope_and_unfiled_predecessor(api):
    """两位客户各有同号簿，另一客户的先件不能作证明；退回后在本簿收齐即可原号办理，两个柜都能补打。"""
    assert store(api,"receipt",who="North")[0] == 200
    assert store(api,"child",who="north",after=[["receipt"]])[0] == 409
    assert store(api,"receipt",who="north",old=True)[0] == 200
    assert store(api,"child",who="north",after=[["receipt"]])[0] == 200
    assert pull(api,"S",1,who="North")[1].get("desk") == "web"
    assert pull(api,"S",1,who="north")[1].get("desk") == "print"
    assert pull(api,"T",1,old=True,who="north")[1].get("job") == "child"
