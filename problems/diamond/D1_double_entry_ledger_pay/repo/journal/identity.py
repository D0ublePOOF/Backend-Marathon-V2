from errors import Rejected

def check_repeat(record, src, dst, amount, fee):
    if (record["kind"], record["payer"], record["payee"], record["amount"]) != ("P", src, dst, amount):
        raise Rejected("CONFLICT")
