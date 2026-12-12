from .item import Difference
from .sql import query


def actual(db,tenant):
    return {row['warehouse']:row['on_hand'] for row in query(db,'current',tenant)}


def missing_rows(expected, observed):
    for name in sorted(expected.keys() & observed.keys()):
        delta = observed[name] - expected[name]
        yield Difference(name,expected[name],observed[name],delta,'count' if delta else 'aligned')


def adjust(db,tenant,entries):
    for entry in entries:
        if entry['observed'] is not None:
            query(db,'assign',int(entry['observed']),tenant,entry['warehouse'])
