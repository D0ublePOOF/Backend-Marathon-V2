from errors import Rejected

def check_repeat(record, src, dst, amount, fee):
    if (record["kind"], record["payer"], record["payee"], record["amount"], record["fee"]) != ("P", src, dst, amount, fee):
        raise Rejected("CONFLICT")
