from client import Client, accepted, burst, same


def bill(key, face, weight=1, rank=0, pool="dock"):
    return dict(id=key, face=str(face), weight=weight, rank=rank, pool=pool)


def event(ref, rev, amount, payer="desk", merchant="shop", undo=None):
    return {"rev":str(rev),"ref":ref,"kind":"R" if undo else "P","from":payer,
            "to":merchant,"principal":str(amount),"origin":undo}


def mandate(c, bills, name="plan"):
    return accepted(c.call("remitMandate",plan=name,merchant="shop",bills=bills))


def tape(c, events, name="paper", rev=None):
    if rev is None:
        rev = max((int(row["rev"]) for row in events), default=0)
    return accepted(c.call("remitArchive",tape=name,merchant="shop",revision=str(rev),events=events))


def apply(c, name="folio", source=None, parent=None, routes=None):
    return c.call("remitApply", roll=name, plan="plan", source=source or {"tape":"paper"},
                  parent=parent,routes=routes if routes is not None else [{"payer":"desk","pool":"dock"}])


def sheet(c, bills, events):
    mandate(c,bills)
    tape(c,events)
    return accepted(apply(c))


def paid(receipt):
    return {row["id"]:row["paid"] for row in receipt["bills"]}


def err(reply,code):
    same(reply.get("code"),code,getattr(reply,"operation",""),("code",))
    same(reply.get("ok"),False,getattr(reply,"operation",""),("ok",))


def remit_signed_docs(db):
    with Client(db) as c:
        rows=[bill("𐀀",10),bill("私",4)]
        got=mandate(c,rows)
        same([b["id"] for b in got["bills"]],["私","𐀀"])
        rows[0]["face"]="0010"
        same(mandate(c,list(reversed(rows))),got)
        rows[0]["weight"]=2
        err(c.call("remitMandate",plan="plan",merchant="shop",bills=rows),"CONFLICT")


def remit_archival_bound(db):
    with Client(db) as c:
        a=event("a",2,5); b=event("b",12,7)
        err(c.call("remitArchive",tape="paper",merchant="shop",revision="8",events=[a,b]),"INVALID")
        receipt=tape(c,[b,a])
        a={**a,"principal":"005","rev":"002"}
        same(tape(c,[a,b]),receipt)
        err(c.call("remitArchive",tape="paper",merchant="shop",revision="12",events=[a,{**b,"ref":"c"}]),"CONFLICT")


def remit_capped_weight(db):
    with Client(db) as c:
        r=sheet(c,[bill("cap",2,8),bill("large",70,3),bill("last",60),bill("later",5,99,1)],
                [event("incoming",2,13)])
        same((paid(r),r["excess"]),({"cap":"2","large":"8","last":"3","later":"0"},"0"))


def remit_residue_collation(db):
    with Client(db) as c:
        r=sheet(c,[bill("𐀀",80),bill("私",80),bill("A",80)],[event("in",1,5)])
        same(paid(r),{"A":"2","私":"2","𐀀":"1"})


def remit_rank_pool(db):
    with Client(db) as c:
        rows=[bill("early",3),bill("later",4,rank=9),bill("else",90,pool="shop2")]
        r=sheet(c,rows,[event("a",1,10),event("b",4,12,payer="absent"),event("c",5,5,merchant="else")])
        same((paid(r),r["receipts"],r["applied"],r["excess"]),({"early":"3","later":"4","else":"0"},2,"7","15"))


def remit_big_minor_units(db):
    with Client(db) as c:
        n=10**24+1
        r=sheet(c,[bill("A",2*n,2),bill("B",2*n)],[event("high",1,n)])
        q,rem=divmod(n,3)
        same((paid(r),r["applied"]),({"A":str(2*q+(1 if rem else 0)),"B":str(q+(1 if rem==2 else 0))},str(n)))


def remit_unwind_at_original_shares(db):
    with Client(db) as c:
        r=sheet(c,[bill("a",3),bill("b",4,rank=1)],
                [event("one",1,5), event("two",3,5),event("back",4,5,undo="one")])
        same((paid(r),r["receipts"],r["held"],r["excess"]),({"a":"0","b":"2"},2,1,"3"))
        trace=accepted(c.call("remitTrace",roll="folio",ref="one"))
        same(accepted(c.call("remitTrace",roll="folio",ref="back")),trace)
        same([(x["principal"],x["shares"]) for x in trace["events"]],
             [("5",[{"bill":"a","amount":"3"},{"bill":"b","amount":"2"}]),
              ("-5",[{"bill":"a","amount":"-3"},{"bill":"b","amount":"-2"}])])


def remit_bad_origins(db):
    with Client(db) as c:
        mandate(c,[bill("A",5)])
        a=event("x",1,5)
        cases=[[event("bad",2,5,undo="x")],[a,event("bad",2,7,undo="x")],
               [a,event("bad",2,5,merchant="other",undo="x")],
               [a,event("ok",2,5,undo="x"),event("bad",3,5,undo="x")]]
        for i,events in enumerate(cases):
            name=str(i);tape(c,events,name)
            err(apply(c,source={"tape":name}),"RECONCILE")
        tape(c,[a,event("fixed",2,5,undo="x")],"good")
        same(accepted(apply(c,source={"tape":"good"}))["held"],0)


def live(c):
    for key,start in [("desk","200"),("shop","0"),("other","0")]:
        accepted(c.call("open",account=key,opening=start))
    accepted(c.call("post",ref="in",**{"from":"desk","to":"shop","amount":"18","fee":"3"}))
    accepted(c.call("post",ref="out",**{"from":"shop","to":"other","amount":"2","fee":"0"}))


def freeze(c,batch):
    s=accepted(c.call("closingPreview",batch=batch))
    accepted(c.call("closingCommit",batch=batch,revision=s["revision"]))
    return s["revision"]


def remit_posted_window(db):
    with Client(db) as c:
        live(c);mandate(c,[bill("debt",50)])
        rev=freeze(c,"noon")
        accepted(c.call("post",ref="next",**{"from":"desk","to":"shop","amount":"5","fee":"2"}))
        got=accepted(apply(c,source={"batch":"noon"}))
        same((got["revision"],got["applied"],got["receipts"]),(rev,"18",1))
        same(accepted(c.call("balance",account="shop"))["balance"],"21")


def remit_snapshot_status(db):
    with Client(db) as c:
        live(c);mandate(c,[])
        s=accepted(c.call("closingPreview",batch="wait"))
        err(apply(c,source={"batch":"wait"}),"PENDING")
        accepted(c.call("open",account="x",opening="0"))
        accepted(c.call("closingCommit",batch="wait",revision=s["revision"]))
        err(apply(c,source={"batch":"wait"}),"SUPERSEDED")


def remit_cutover_between_sources(db):
    with Client(db) as c:
        live(c);mandate(c,[bill("debt",8)])
        old=freeze(c,"noon")
        tape(c,[event("in",4,18)],rev=old)
        initial=accepted(apply(c))
        # Fund the merchant for the full return after its unrelated outgoing payment.
        accepted(c.call("post",ref="cover",**{"from":"desk","to":"shop","amount":"2","fee":"0"}))
        accepted(c.call("reverse",ref="in",undo="refund"))
        freeze(c,"late");final=accepted(apply(c,"late",{"batch":"late"},"folio"))
        same((initial["excess"],final["receipts"],final["held"],final["applied"],final["excess"]),
             ("10",2,1,"0","2"))
        entries=accepted(c.call("remitTrace",roll="late",ref="in"))["events"]
        same((entries[1]["ref"],entries[1]["principal"],entries[1]["excess"]),("refund","-18","-10"))


def remit_same_totals_changed_prefix(db):
    with Client(db) as c:
        base=[event("in",1,8),event("again",2,3)]
        sheet(c,[bill("A",20)],base)
        tape(c,[event("in",1,7),event("again",2,4),event("next",3,1)],"amended")
        err(apply(c,"next",{"tape":"amended"},"folio"),"HISTORY")
        tape(c,base+[event("next",3,1)],"accepted")
        same(accepted(apply(c,"next",{"tape":"accepted"},"folio"))["applied"],"12")


def remit_ancestry_and_siblings(db):
    with Client(db) as c:
        base=[event("a",1,3)]
        sheet(c,[bill("A",4)],base)
        tape(c,base+[event("b",5,3)],"add")
        accepted(apply(c,"second",{"tape":"add"},"folio"))
        accepted(apply(c,"sibling",{"tape":"add"},"folio"))
        accepted(apply(c,"third",{"tape":"add"},"second"))
        got=accepted(c.call("remitCompare",before="folio",after="third"))
        same((got["rows"],got["applied"],got["excess"]),([{"id":"A","before":"3","after":"4","delta":"1"}],"1","2"))
        for x,y in [("second","sibling"),("third","folio")]:
            err(c.call("remitCompare",before=x,after=y),"LINEAGE")
        err(apply(c,"wrong",{"tape":"add"},"folio",routes=[]),"LINEAGE")


def remit_paper_replay_and_race(db):
    with Client(db) as c:
        got=sheet(c,[bill("A",6)],[event("p",1,9)])
    with Client(db) as a, Client(db) as b:
        args=dict(sheet="folio",contract="plan",cassette="paper",previous=None,lines=[{"drawer":"desk","tray":"dock"}])
        same(a.call("legacyRemit",**args),got)
        replies=burst([lambda: apply(a,"r"), lambda: apply(b,"r",routes=[])])
        same(sorted(row["ok"] for row in replies),[False,True])
        err(next(row for row in replies if not row["ok"]),"CONFLICT")
        same(accepted(b.call("remitRead",roll="r")),next(row for row in replies if row["ok"]))


def remit_advice_zero_and_swaps(db):
    with Client(db) as c:
        sheet(c,[bill("A",7)],[event("p",1,5),event("q",2,4),event("r",3,5,undo="p")])
        rows=[{"ref":"q","applied":"3","excess":"1"},{"ref":"x","applied":"0","excess":"0"}]
        got=accepted(c.call("remitAdvice",roll="folio",advice="B",lines=rows))
        same([(d["ref"],d["issues"]) for d in got["differences"]],
             [("p",["missing"]),("q",["applied","excess"]),("x",["unexpected"])])
        same((got["expected"],got["actual"]),({"applied":"2","excess":"2"},{"applied":"3","excess":"1"}))
        same(accepted(c.call("remitAdvice",roll="folio",advice="B",lines=rows[::-1])),got)
        err(c.call("remitAdvice",roll="folio",advice="B",lines=[]),"CONFLICT")
        clean=[{"ref":"p","applied":"0","excess":"0"},{"ref":"q","applied":"2","excess":"2"}]
        same(accepted(c.call("remitAdvice",roll="folio",advice="C",lines=clean))["state"],"matched")


CASES = [remit_signed_docs,remit_archival_bound,remit_capped_weight,remit_residue_collation,
         remit_rank_pool,remit_big_minor_units,remit_unwind_at_original_shares,remit_bad_origins,
         remit_posted_window,remit_snapshot_status,remit_cutover_between_sources,
         remit_same_totals_changed_prefix,remit_ancestry_and_siblings,remit_paper_replay_and_race,
         remit_advice_zero_and_swaps]
