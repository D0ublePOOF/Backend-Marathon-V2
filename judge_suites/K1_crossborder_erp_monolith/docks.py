from decimal import Decimal, ROUND_HALF_EVEN


def request(s, action, tenant, station=0, version="v3", **body):
    return s.send(action, {"tenant": tenant, **body}, version, station)


def successful(s, action, tenant, **body):
    status, reply = request(s, action, tenant, **body)
    assert status == 200, f"{action}: expected HTTP 200, got {status}, {reply}"
    return reply


def prepare(s, tenant, price="3", n=1):
    successful(s,"open",tenant,stock={"E":1,"W":4,"N":0})
    successful(s,"sale",tenant,order="p",units=n,unit_minor=price,rate="1")
    return successful(s,"refund",tenant,return_ref="r",order="p",units=n)


def depot_consolidation(s):
    t = "trailer-consolidation"
    prepare(s, t, n=3)
    reply = successful(s,"settle",t,return_ref="r",destination="N",rate="0.5",revision=2,station=1)
    assert reply == {"return_ref":"r","destination":"N","rate":"0.5","variance":"-5","revision":3}, reply
    book = successful(s,"snapshot",t)
    assert book == {"revision":3,"stock":{"E":0,"W":2,"N":3},"net":"0","posting_count":2}, book
    moves = successful(s,"report",t,report="movement")["rows"]
    assert [row["reason"] for row in moves].count("dock-out") == 2


def moved_stock_rejection(s):
    t = "book-right-before-loading"
    prepare(s, t, n=3)
    successful(s,"sale",t,order="another",units=2,unit_minor="1",rate="1",station=1)
    snapshot = successful(s,"snapshot",t)
    status, reply = request(s,"settle",t,return_ref="r",destination="N",rate="1",revision=3)
    assert (status,reply) == (409,{"error":"dock_stock_changed"}), (status,reply)
    assert successful(s,"snapshot",t,station=1) == snapshot
    assert successful(s,"report",t,report="dock_closing")["rows"] == []


def retry_counter(s):
    t = "cross-counter-settlement"
    prepare(s,t)
    body = {"tenant":t,"return_ref":"r","destination":"W","rate":"1.50","revision":2}
    replies = s.simultaneous([("settle",body,"v3",idx%2) for idx in range(12)])
    expected = {"return_ref":"r","destination":"W","rate":"1.5","variance":"1","revision":3}
    assert replies == [(200,expected)]*12, replies
    s.restart(1)
    conflict = request(s,"settle",t,return_ref="r",destination="N",rate="1.5",revision=3,station=1)
    assert conflict == (409,{"error":"document_conflict"}), conflict
    assert successful(s,"snapshot",t)["revision"] == 3


def fractional_rate_desk(s):
    t = "desktop-fx-adapter"
    credit = prepare(s,t,price="9007199254740993")["credit"]
    rate = "100000000.00000001"
    reply = successful(s,"settle",t,version="v2",receiving_depot="N",book_revision=2,credit_no="r",exchange_rate=rate)
    expected = (Decimal(credit) * Decimal(rate)).to_integral_value(rounding=ROUND_HALF_EVEN)-Decimal(credit)
    assert (reply["rate"],reply["variance"]) == (rate, str(expected)), reply
    rows = successful(s,"report",t,report="dock_closing",station=1)["rows"]
    assert rows == [{"ref":"r","destination":"N","revision":3,"variance":str(expected)}], rows


CASES = (depot_consolidation, moved_stock_rejection, retry_counter, fractional_rate_desk)
