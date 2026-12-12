"""The mutual fund's signed intake register. Each correction keeps the original ticket's place."""
import json
from dataclasses import dataclass

from .errors import DomainError


@dataclass(frozen=True)
class Paper:
    seq: int
    notice: str
    day: int
    replaces: str | None
    entry: dict


class Register:
    def __init__(self, db, tenant, fund, known):
        self.received = {}
        self.roots = {}
        self.latest = {}
        rows = db.execute(
            "SELECT seq,notice,day,replaces,entry FROM fund_paper "
            "WHERE tenant=? AND fund=? AND seq<=? ORDER BY seq", (tenant, fund, known))
        for seq, notice, day, replaces, raw in rows:
            self.accept(Paper(seq, notice, day, replaces, json.loads(raw)))

    def accept(self, paper):
        root = paper.notice
        if paper.replaces is not None:
            old = self.received.get(paper.replaces)
            if old is None:
                raise DomainError("fund_conflict")
            root = self.roots[old.notice]
            if self.latest[root] is not old:
                raise DomainError("fund_conflict")
            if (old.entry["kind"] != paper.entry["kind"]
                    or old.entry.get("charge") != paper.entry.get("charge")):
                raise DomainError("fund_conflict")
        self.received[paper.notice] = paper
        self.roots[paper.notice] = root
        self.latest[root] = paper

    def business_order(self, through):
        effective = [(paper.day, self.received[root].seq, root, paper.entry)
                     for root, paper in self.latest.items() if paper.day <= through]
        return sorted(effective, key=lambda row: (row[0], row[1]))


def head(db, tenant, fund):
    return db.execute("SELECT coalesce(max(seq),0) FROM fund_paper WHERE tenant=? AND fund=?",
                      (tenant, fund)).fetchone()[0]


def insert(db, tenant, fund, paper):
    raw = json.dumps(paper.entry, ensure_ascii=False, separators=(",", ":"))
    db.execute("INSERT INTO fund_paper(tenant,fund,seq,notice,day,replaces,entry) VALUES(?,?,?,?,?,?,?)",
               (tenant, fund, paper.seq, paper.notice, paper.day, paper.replaces, raw))


def controlled(db, tenant, fund, names):
    for name in names:
        reserved = db.execute("SELECT 1 FROM pool_archive WHERE tenant=? AND fund=? "
                              "AND (posting=? OR root_notice=?) LIMIT 1", (tenant, fund, name, name)).fetchone()
        if reserved is not None:
            return True
    return False
