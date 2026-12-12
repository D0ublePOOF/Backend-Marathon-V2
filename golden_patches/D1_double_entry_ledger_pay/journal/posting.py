from accounts import row
from amounts import cents
from errors import Rejected
from identity import check_repeat
from legs import write_legs
from vouchers import find, receipt, reserve

def settle(db, command):
    src, dst, ref = command["from"], command["to"], command["ref"]
    amount, fee = cents(command["amount"]), cents(command["fee"])
    if src == dst or src.startswith("@") or dst.startswith("@") or amount == 0:
        raise Rejected("INVALID")
    previous = find(db, ref)
    if previous:
        check_repeat(previous, src, dst, amount, fee)
        return receipt(ref)
    if row(db, src)["balance"] < amount + fee:
        raise Rejected("FUNDS")
    row(db, dst)
    reserve(db, ref, "P", src, dst, amount, fee)
    write_legs(db, ref, [(src, -amount-fee), (dst, amount), ("@fees", fee)])
    return receipt(ref)
