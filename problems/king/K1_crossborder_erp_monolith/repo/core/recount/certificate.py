from ..clearance.evidence_frames import certificate


def seal(engine, tenant, packet, count, revision, rows):
    data = [list(entry.wire()) for entry in rows]
    return certificate(engine,tenant,[packet,count],revision,data)
