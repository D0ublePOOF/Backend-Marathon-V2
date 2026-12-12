"""Replay dated credits, covered losses and returns at their original funding source."""
import heapq
from dataclasses import dataclass, field

from .errors import DomainError


@dataclass
class Credit:
    notice: str
    face: int
    until: int
    order: int
    spent: int = 0

    def receipt(self, through):
        unspent = self.face - self.spent
        available = unspent if through <= self.until else 0
        return {"credit": self.notice, "face": str(self.face), "spent": str(self.spent),
                "available": str(available), "expired": str(unspent - available)}


@dataclass
class Allocation:
    source: Credit
    amount: int


@dataclass
class Charge:
    notice: str
    face: int
    uncovered: int
    returned: int = 0
    pieces: list[Allocation] = field(default_factory=list)

    def receipt(self):
        return {"charge": self.notice, "face": str(self.face), "returned": str(self.returned),
                "uncovered": str(self.uncovered),
                "allocations": [{"credit": p.source.notice, "amount": str(p.amount)} for p in self.pieces]}


class Position:
    def __init__(self, sheets):
        self.credits = {}
        self.charges = {}
        self.due = []
        for day, order, notice, entry in sheets:
            amount = int(entry["amount"])
            if entry["kind"] == "credit":
                credit = Credit(notice, amount, entry["until"], order)
                self.credits[notice] = credit
                if amount:
                    self.make_available(credit)
            elif entry["kind"] == "charge":
                self.charges[notice] = self.charge(day, notice, amount)
            else:
                self.refund(day, entry["charge"], amount)

    def make_available(self, credit):
        heapq.heappush(self.due, (credit.until, credit.order, credit.notice))

    def charge(self, day, notice, amount):
        debit = Charge(notice, amount, amount)
        while self.due and debit.uncovered:
            until, _, source = self.due[0]
            if until < day:
                heapq.heappop(self.due)
                continue
            credit = self.credits[source]
            paid = min(debit.uncovered, credit.face - credit.spent)
            debit.pieces.append(Allocation(credit, paid))
            credit.spent += paid
            debit.uncovered -= paid
            if credit.spent == credit.face:
                heapq.heappop(self.due)
        return debit

    def refund(self, day, target, amount):
        debit = self.charges.get(target)
        if debit is None or amount > debit.face - debit.returned:
            raise DomainError("fund_history")
        debit.returned += amount
        unsecured = min(debit.uncovered, amount)
        debit.uncovered -= unsecured
        left = amount - unsecured
        while left:
            piece = debit.pieces[-1]
            credit = piece.source
            restored = min(left, piece.amount)
            if credit.spent == credit.face and day <= credit.until:
                self.make_available(credit)
            credit.spent -= restored
            left -= restored
            piece.amount -= restored
            if not piece.amount:
                debit.pieces.pop()

    def statement(self, fund, known, through):
        credits = [c.receipt(through) for c in self.credits.values()]
        charges = [c.receipt() for c in self.charges.values()]
        return {"fund": fund, "known": known, "through": through, "credits": credits, "charges": charges,
                "available": str(sum(int(c["available"]) for c in credits)),
                "expired": str(sum(int(c["expired"]) for c in credits)),
                "uncovered": str(sum(c.uncovered for c in self.charges.values()))}
