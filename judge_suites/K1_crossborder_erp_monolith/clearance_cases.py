import hashlib
import json
from docks import request, successful


def packet_large_amount(s):
    t = 'large-clearance-book'
    successful(s, 'open', t, stock={'E': 10, 'W': 5})
    price = '9007199254740993'
    successful(s, 'sale', t, order='贵价单', units=1, unit_minor=price, rate='1')
    packet = successful(s, 'clearance-draft', t, packet='000817', revision=1, station=1)
    assert packet['net'] == price, packet
    envelope = json.dumps([t, '000817', 1, [['E', 9], ['W', 5]]], ensure_ascii=False, separators=(',', ':'))
    assert packet['digest'] == hashlib.sha256(f'{envelope}\n{price}\n'.encode()).hexdigest(), packet
    assert successful(s, 'clearance-view', t, version='v1', envelope='000817') == packet


def stale_clearance_cannot_be_sealed(s):
    t = 'stale-customs-draft'
    successful(s, 'open', t, stock={'E': 5})
    packet = successful(s, 'clearance-draft', t, packet='before', revision=0)
    successful(s, 'sale', t, order='a', units=1, unit_minor='10', rate='1')
    assert request(s, 'clearance-seal', t, packet='before', revision=0, digest=packet['digest'], station=1) == (409, {'error':'stale_packet'})
    assert successful(s, 'clearance-view', t, packet='before') == packet
    assert request(s, 'clearance-draft', t, packet='before', revision=1) == (409, {'error':'packet_conflict'})


def parallel_clearance_replays_across_editions(s):
    t = 'archive-cross-desk'
    successful(s, 'open', t, stock={'A': 3})
    packet = successful(s, 'clearance-draft', t, version='v1', envelope='00099', cutoff=0)
    assert packet['packet'] == '00099', packet
    mismatched = request(s, 'clearance-seal', t, packet='00099', revision=0, digest='1'*64)
    assert mismatched == (409, {'error':'packet_conflict'}), mismatched
    request_body = {'tenant':t, 'packet_id':'00099', 'book_revision':0, 'checksum':packet['digest']}
    results = s.simultaneous([('clearance-seal', request_body, 'v2', index % 2) for index in range(8)])
    sealed = {**packet, 'state':'sealed', 'sealed_revision':0}
    assert results == [(200, sealed)]*8, results
    successful(s, 'sale', t, order='later', units=1, unit_minor='1', rate='1')
    s.restart(1)
    assert successful(s, 'clearance-seal', t, packet='00099', revision=0, digest=packet['digest'], station=1) == sealed
    assert successful(s, 'clearance-audit', t, packet='00099')['events'] == [
        {'phase':'draft', 'station':'counter', 'revision':0},
        {'phase':'seal', 'station':'desktop', 'revision':0},
    ]


CASES = (packet_large_amount, stale_clearance_cannot_be_sealed, parallel_clearance_replays_across_editions)
