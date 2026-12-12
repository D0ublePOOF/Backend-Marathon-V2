from ..clearance.evidence_store import head, scan
from ..errors import DomainError


def records(db,tenant,packet):
    metadata = head(db,tenant,packet)
    if metadata is None:
        raise DomainError('unknown_evidence',404)
    return metadata['receipt'], scan(db,tenant,packet,0,metadata['count'])
