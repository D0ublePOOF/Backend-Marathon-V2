from client import Client, accepted, same
from relief_cases import ask,err,member,row,shard,rota,plan,step,pair


def board_station_strip_handover(db):
    fields = dict(edition="yard-v1",channel="运单",station="夜班",roll="角站",at="00037",
                  base="80",tail="91",operators=["派件人一","派件人二"])
    cards = [
        ["3","已办","S","1","0","0","~","~"],
        ["5","外来租约","H","2","1","2","+6","-2"],
        ["3","缓办","W","1","0","0","~","+7"],
    ]
    with Client(db) as c:
        err(c.call("legacyBoardTape",**{**fields,"tail":"90"},cards=cards),"INVALID")
        err(c.call("legacyBoardTape",**fields,cards=[cards[0],cards[1],["3","坏时钟","W","0","0","0","~","-99"]]),"INVALID")
        old=accepted(c.call("legacyBoardTape",**fields,cards=cards))
        wanted=[row(83,"已办","acked",1),row(88,"外来租约","leased",2,1,"派件人二",43,35),
                row(91,"缓办","delayed",1,0,due=44)]
        same(old["rows"],wanted)
        same(accepted(ask(c,"boardTape",tape="角站",now=37,rows=wanted[::-1])),old)
        rota(c,[member("夜间员")])
        shift=accepted(plan(c,[shard("外场",["缓办","已办","外来租约"])],source={"tape":"角站"}))
        same((shift["placements"][0]["work"],shift["placements"][0]["floor"]),(2,83))
        err(step(c,[pair("外场","夜间员")],now=42),"FENCE")
        same(accepted(step(c,[pair("外场","夜间员")],now=43))["owners"],
             [{"shard":"外场","member":"夜间员"}])
