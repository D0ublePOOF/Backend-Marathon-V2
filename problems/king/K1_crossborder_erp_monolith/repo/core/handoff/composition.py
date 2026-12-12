from .summary import totals


def freeze(packet,recount,evidence,digest):
    count = totals(evidence)
    return {'packet':packet,'recount':recount,'evidence_digest':digest,'counts':count,'rows':evidence}
