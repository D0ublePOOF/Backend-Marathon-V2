from client import Client, accepted, same
from remit_cases import bill, event, mandate, apply, err, tape


def remit_counter_tape_control(db):
    rows = [
        {"gap":"3", "bill":"a", "drawer":"desk", "yuan":"90071992547409.93",
         "control":"90071992547409.93"},
        {"gap":"2", "bill":"r", "drawer":"desk", "yuan":"-90071992547409.93",
         "original":"a", "control":"0"},
    ]
    args = {"cassette":"paper", "counter":"shop", "base":"0002", "last":"10", "rows":rows}
    with Client(db) as c:
        got = accepted(c.call("legacyRemitTape",**args))
        amount = "9007199254740993"
        same(tape(c,[event("r",7,amount,undo="a"),event("a",5,amount)],rev=10),got)
        mandate(c,[bill("A",100)])
        same(accepted(apply(c))["held"],0)


def remit_counter_rejected_strip_reuses_cassette(db):
    row = {"gap":"3","bill":"x","drawer":"desk","yuan":"1.2","control":"1.19"}
    args = {"cassette":"paper","counter":"shop","base":"1","last":"8"}
    with Client(db) as c:
        err(c.call("legacyRemitTape",**args,rows=[row]),"INVALID")
        err(c.call("legacyRemitTape",**args,rows=[{**row,"gap":"8","control":"1.20"}]),"INVALID")
        good = accepted(c.call("legacyRemitTape",**args,rows=[{**row,"control":"1.20"}]))
        same((good["events"][0]["principal"],good["events"][0]["rev"]),("120","4"))
