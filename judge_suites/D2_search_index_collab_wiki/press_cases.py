from race import burst


def send(a, path, data):
    return a("POST","/press/"+path,data)


def filed(reply, operation, allowed):
    status, body = reply
    if status not in allowed:
        if isinstance(body, dict) and body.get("error") is not None:
            public_path = ("error",)
            actual, expected = body["error"], None
            assert actual == expected
        public_path = ()
        actual, expected = status, allowed[0]
        assert actual == expected
    return body


def row(doc,body,rev=1,retired=False):
    return dict(doc=doc,rev=rev,body=body,retired=retired)


def archive(a, rows, tape="pack"):
    reply=send(a,"tapes",dict(tape=tape,rows=rows))
    return filed(reply, "/press/tapes", (201,200))


def join(key,*uses):
    return dict(id=key,type="join",parts=[dict(use=u) if isinstance(u,str) else u for u in uses])


def cut(key, doc, begin, end, unit="scalar", tape="pack", rev=1):
    source=dict(doc=doc,rev=rev)
    if tape is not None: source["tape"]=tape
    return dict(id=key,type="cut",source=source,begin=begin,end=end,unit=unit)


def print_issue(a, nodes, root="page", issue="E"):
    return send(a,"editions",dict(issue=issue,root=root,nodes=nodes))


def made(a, nodes, root="page", issue="E"):
    reply=print_issue(a,nodes,root,issue)
    return filed(reply, "/press/editions", (201,))


def lookup(a, op, data):
    return send(a,"editions/E/"+op,data)


def duplicated(a):
    archive(a,[row("A","😀North!")])
    return made(a,[cut("x","A",0,6),dict(type="ink",id="bar",text="|"),join("page","x","bar","x")])


def edit(a, items, ticket="T"):
    return lookup(a,"corrections",dict(ticket=ticket,edits=items))


def mark(lo,hi,was,new,unit="scalar"):
    return dict(begin=lo,end=hi,unit=unit,was=was,replacement=new)


def test_press_archived_tape_identity(desks):
    a,b,_=desks
    rows=[row("𐀀","x"),row("私","y",2),row("私","z")]
    old=archive(a,rows)
    assert [(x["doc"],x["rev"]) for x in old["rows"]]==[("私",1),("私",2),("𐀀",1)]
    assert send(b,"tapes",dict(tape="pack",rows=rows[::-1]))==(200,old)
    assert send(b,"tapes",dict(tape="pack",rows=rows[:2]))==(409,{"error":"conflict"})


def test_press_quotes_overlap(desks):
    a,_,_=desks;archive(a,[row("A","🙂aaa!")])
    quote=dict(id="page",type="quote",source=dict(tape="pack",doc="A",rev=1),exact="aa")
    assert print_issue(a,[quote])==(409,{"error":"ambiguous"})
    assert print_issue(a,[dict(quote,prefix="q")])==(404,{"error":"quote"})
    receipt=made(a,[dict(quote,suffix="!")])
    assert (receipt["body"],lookup(a,"map",dict(begin=0,end=2))[1]["rows"][0]["source"]["range"])==("aa",[2,4])


def test_press_hidden_cycle_is_not_filed(desks):
    a,_,_=desks;ink=dict(id="page",type="ink",text="ok")
    assert print_issue(a,[ink,join("x","y"),join("y","x")])==(409,{"error":"cycle"})
    assert print_issue(a,[ink,join("x","lost")])==(404,{"error":"part"})
    assert made(a,[ink])["body"]=="ok"


def test_press_pinned_sources_not_heads(desks):
    a,b,_=desks
    def write(base,text):
        return a("POST","/write/desk",dict(doc="N",base=base,text=text,action="replace"))
    assert write(0,"😀old")[0] in (200,201)
    assert write(1,"new")[0]==200
    source=cut("page","N",4,7,"byte",None)
    old=made(b,[source])
    assert old["body"]=="old"
    assert write(2,"changed")[0]==200
    assert b("GET","/press/editions/E")== (200,old)
    assert b("GET","/search?word=new")[1]==[]


def test_press_disagreeing_full_witnesses(desks):
    a,_,_=desks
    archive(a,[row("A","word and tail")],"first")
    archive(a,[row("A","word other tail")],"other")
    x=cut("page","A",0,4,tape="first")
    y=cut("other","A",0,4,tape="other")
    assert print_issue(a,[x,y])==(409,{"error":"witness"})
    archive(a,[row("A","word and tail",retired=True)],"gone")
    assert print_issue(a,[cut("page","A",0,4,tape="gone")])==(409,{"error":"retired"})
    assert made(a,[x])["body"]=="word"


def test_press_nested_layout_boundaries(desks):
    a,_,_=desks;archive(a,[row("南","🙂甲X")])
    source=cut("s","南",0,3)
    mix=join("mix","s",dict(use="s",begin=4,end=7,unit="byte"))
    bad=join("page",dict(use="mix",begin=1,end=4,unit="utf16"))
    assert print_issue(a,[bad,mix,source])==(422,{"error":"range"})
    root=join("page",dict(use="mix",begin=2,end=5,unit="utf16"))
    got=made(a,[root,mix,source])
    assert (got["body"],got["scalars"],got["bytes"],got["runs"])==("甲X甲",3,7,2)


def test_press_map_segments_trimmed(desks):
    a,_,_=desks;archive(a,[row("A","x🌿中Q"),row("B","Z")])
    left=cut("a","A",1,2);right=cut("b","A",2,4)
    nodes=[left,right,cut("z","B",0,1),dict(id="gap",type="ink",text="—"),join("page","a","b","gap","z")]
    got=made(a,nodes)
    assert got["runs"]==3
    status,body=lookup(a,"map",dict(begin=4,end=11,unit="byte"))
    assert status==200 and body["rows"]==[dict(out=[1,3],source=dict(doc="A",rev=1,range=[2,4],bytes=[5,9])),
                                         dict(out=[3,4],source=None)]


def test_press_reverse_finds_complete_copies(desks):
    a,_,_=desks;archive(a,[row("A","😀lime")])
    made(a,[cut("all","A",0,5),cut("piece","A",1,3),join("page","all","piece","all")])
    result=lookup(a,"where",dict(doc="A",rev=1,begin=4,end=8,unit="byte"))
    assert result==(200,dict(issue="E",ranges=[[1,5],[8,12]]))
    assert lookup(a,"where",dict(doc="A",rev=1,begin=1,end=4,unit="byte"))==(422,{"error":"range"})


def test_press_mirrored_corrections(desks):
    a,b,_=desks;old=duplicated(a)
    first=mark(1,6,"North","南")
    status,got=edit(a,[first,mark(8,13,"North","南")])
    assert status==201 and got["body"]=="😀南|😀南"
    assert got["patches"]==[dict(doc="A",rev=1,begin=1,end=6,was="North",replacement="南",copies=[[1,6],[8,13]])]
    assert edit(b,[mark(4,9,"North","南","byte")])==(200,got)
    assert b("GET","/press/editions/E")== (200,old)


def test_press_clipped_requires_unambiguous_copies(desks):
    a,_,_=desks;archive(a,[row("A","abcdef")])
    made(a,[cut("full","A",0,6),cut("piece","A",1,3),join("page","full","piece")])
    assert edit(a,[mark(0,4,"abcd","K")])==(409,{"error":"clipped"})
    ok=edit(a,[mark(1,3,"bc","")]);assert ok[0]==201 and ok[1]["body"]=="adef"


def test_press_seam_and_stale_text(desks):
    a,_,_=desks;duplicated(a)
    assert edit(a,[mark(5,8,"h|😀","Q")])==(409,{"error":"seam"})
    assert edit(a,[mark(1,3,"no","Q")])==(409,{"error":"stale"})
    assert edit(a,[mark(1,3,"No","Q")])[0]==201


def test_press_overlaps_across_repeats(desks):
    a,_,_=desks;duplicated(a)
    assert edit(a,[mark(1,4,"Nor","u"),mark(9,12,"ort","v")])==(409,{"error":"overlap"})
    assert edit(a,[mark(1,3,"No","m"),mark(8,10,"No","n")])==(409,{"error":"overlap"})
    status,reply=edit(a,[mark(11,13,"th","z"),mark(1,3,"No","q")])
    assert status==201 and reply["body"]=="😀qrz|😀qrz"


def test_press_racing_edition_and_tickets(desks):
    a,b,reopen=desks
    nodes=[cut("page","A",0,2)]
    archive(a,[row("A","42")])
    results=burst([lambda:print_issue(a,nodes),lambda:print_issue(b,nodes)])
    assert sorted(res[0] for res in results)==[200,201]
    edits=[[mark(0,1,"4","x")],[mark(0,1,"4","y")]]
    results=burst([lambda i=i,s=s:edit(s,edits[i]) for i,s in enumerate((a,b))])
    assert sorted(x[0] for x in results)==[201,409]
    win=next(x[1] for x in results if x[0]==201)
    with reopen() as fresh: assert fresh("GET","/press/editions/E/corrections/T")==(200,win)


def impression(a,cards,proof="P"):
    return lookup(a,"impressions",dict(proof=proof,cards=cards))


def card(leaf,text,*lines):
    return dict(leaf=leaf,body=text,lines=[dict(count=count,source=src) for count,src in lines])


def test_press_impression_folded_pages(desks):
    a,b,_=desks;duplicated(a);src=dict(doc="A",rev=1,byte=0)
    first=card(1,"😀North|",(6,src),(1,None));last=card(2,"😀North",(6,src))
    ok=impression(a,[last,first])
    assert ok[0]==201 and (ok[1]["state"],ok[1]["expected"],ok[1]["differences"])==("verified",13,[])
    same=card(1,"😀North|😀North",(6,src),(1,None),(6,src))
    assert impression(b,[same])==(200,ok[1])
    assert impression(b,[card(1,"x",(1,None))])==(409,{"error":"conflict"})


def test_press_impression_aggregates_all_causes(desks):
    a,_,_=desks;duplicated(a);src=dict(doc="A",rev=1,byte=0)
    assert impression(a,[card(2,"a",(1,None))])==(422,{"error":"leaves"})
    assert impression(a,[card(1,"abc",(2,src))])==(422,{"error":"coverage"})
    result=impression(a,[card(1,"😀NoXX",(3,src),(2,None))])
    assert result[0]==201 and result[1]["differences"]==[
        dict(begin=3,end=5,reasons=["ink","origin"]),dict(begin=5,end=13,reasons=["missing"])]


def test_press_concordance_uses_frozen_native_boundaries(desks):
    a,_,_=desks;archive(a,[row("A","😀 NORD nordic")])
    made(a,[cut("word","A",2,6),cut("half","A",7,11),dict(id="ink",type="ink",text="NORD"),
            join("page","half","ink","word","word")])
    result=lookup(a,"concordance",dict(word="NoRd"))
    assert result==(200,dict(issue="E",word="nord",hits=[
        dict(doc="A",rev=1,match="NORD",bytes=[5,9],printed=[[8,12],[12,16]])]))
