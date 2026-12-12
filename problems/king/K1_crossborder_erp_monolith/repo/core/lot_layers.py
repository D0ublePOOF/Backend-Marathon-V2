"""FIFO cost cards for the warehouse valuation journal."""

from collections import defaultdict, deque
from dataclasses import dataclass
from itertools import islice


@dataclass(frozen=True)
class Span:
    root: str
    start: int
    units: int
    step: int = 1

    def part(self, offset, units):
        return Span(self.root, self.start + offset * self.step, units, self.step)

    def reverse(self):
        return Span(self.root, self.start + (self.units - 1) * self.step, self.units, -self.step)


def section(parts, offset, units):
    for part in parts:
        if offset >= part.units:
            offset -= part.units
            continue
        count = min(units, part.units - offset)
        yield part.part(offset, count)
        units -= count
        if not units:
            break
        offset = 0


def rounded(numerator, denominator):
    whole, remainder = divmod(numerator, denominator)
    above_half = remainder * 2 > denominator
    half_after_odd = remainder * 2 == denominator and whole % 2
    return whole + int(bool(above_half or half_after_odd))


def following_month(month):
    year, number = map(int, month.split("-"))
    return f"{year + number // 12:04d}-{number % 12 + 1:02d}"


class Cards:
    def __init__(self, journal=False):
        self.journal = journal
        self.closed = None
        self.on_hand = defaultdict(int)
        self.stock = defaultdict(deque)
        self.debts = defaultdict(deque)
        self.covered = defaultdict(int)
        self.bindings = defaultdict(list)
        self.quantities = {}
        self.prices = {}
        self.estimates = set()
        self.purchases = {}
        self.advices = defaultdict(list)
        self.voided = set()
        self.events = {}
        self.moves = {}
        self.parts = {}
        self.returned = defaultdict(int)
        self.last_value = {}
        self.periods = defaultdict(dict)

    def receive(self, event):
        key, wh, units = event["ticket"], event["warehouse"], event["units"]
        self.quantities[key] = units
        self.purchases[key] = self.prices[key] = int(event["minor"])
        pending = self.debts[wh]
        offset = 0
        while pending and offset < units:
            issue = pending[0]
            first = self.covered[issue]
            count = min(units - offset, self.quantities[issue] - first)
            self.bindings[issue].append((first, Span(key, offset, count)))
            self.covered[issue] += count
            offset += count
            if self.covered[issue] == self.quantities[issue]:
                pending.popleft()
        if offset < units:
            self.stock[wh].append(Span(key, offset, units - offset))
        self.parts[key] = [Span(key, 0, units)]
        self.on_hand[wh] += units

    def issue(self, event):
        key, wh, units = event["ticket"], event["warehouse"], event["units"]
        stock = self.stock[wh]
        picked = []
        remaining = units
        while stock and remaining:
            part = stock.popleft()
            take = min(part.units, remaining)
            picked.append(part.part(0, take))
            if take < part.units:
                stock.appendleft(part.part(take, part.units - take))
            remaining -= take
        if remaining:
            self.quantities[key] = remaining
            self.prices[key] = int(event["estimate"]) * remaining
            self.estimates.add(key)
            self.debts[wh].append(key)
            picked.append(Span(key, 0, remaining))
        self.parts[key] = picked
        self.on_hand[wh] -= units

    def put_back(self, event):
        key, parent, units = event["ticket"], event["issue"], event["units"]
        origin = self.moves[parent]
        wh = origin["warehouse"]
        event.update(warehouse=wh, order=origin["order"])
        end = origin["units"] - self.returned[parent]
        pieces = list(section(self.parts[parent], end - units, units))
        pieces = [part.reverse() for part in reversed(pieces)]
        self.parts[key] = pieces
        self.stock[wh].extend(pieces)
        self.returned[parent] += units
        self.on_hand[wh] += units

    def reprice(self, event):
        receipt = event["receipt"]
        self.advices[receipt].append((event["ticket"], int(event["minor"])))
        self.prices[receipt] = int(event["minor"])
        return self.moves[receipt]["warehouse"]

    def cancel_advice(self, event):
        advice = event["correction"]
        receipt = self.events[advice]["receipt"]
        self.voided.add(advice)
        prices = self.advices[receipt]
        self.prices[receipt] = next((value for ref, value in reversed(prices) if ref not in self.voided),
                                    self.purchases[receipt])
        return self.moves[receipt]["warehouse"]

    def resolve(self, part):
        if part.root not in self.estimates:
            return [part]
        low = min(part.start, part.start + (part.units - 1) * part.step)
        stop = low + part.units
        cursor = low
        mapped = []
        for begin, replacement in self.bindings[part.root]:
            if begin >= stop:
                break
            left, right = max(low, begin), min(stop, begin + replacement.units)
            if left < right:
                mapped.append(replacement.part(left - begin, right - left))
                cursor = right
        if cursor < stop:
            mapped.append(Span(part.root, cursor, stop - cursor))
        if part.step < 0:
            mapped = [fragment.reverse() for fragment in reversed(mapped)]
        return mapped

    def value(self, part):
        total, units = self.prices[part.root], self.quantities[part.root]
        first = min(part.start, part.start + (part.units - 1) * part.step)
        return rounded(total * (first + part.units), units) - rounded(total * first, units)

    def material(self, key):
        for source in self.parts[key]:
            yield from self.resolve(source)

    def book_changes(self, keys):
        for key in keys:
            event = self.moves[key]
            now = sum(self.value(part) for part in self.material(key))
            old = self.last_value.get(key)
            delta = now - (old or 0)
            if delta or old is None:
                month = event["month"]
                if self.closed is not None and month <= self.closed:
                    month = following_month(self.closed)
                totals = self.periods[event["warehouse"]].setdefault(month, [0, 0])
                if event["kind"] == "receive":
                    totals[0] += delta
                else:
                    totals[1] += -delta if event["kind"] == "return" else delta
            self.last_value[key] = now

    def accept(self, incoming):
        event = dict(incoming)
        key, kind = event["ticket"], event["kind"]
        self.events[key] = event
        if kind == "close":
            self.closed = event["month"]
            return
        if kind == "receive":
            self.receive(event)
        elif kind == "issue":
            self.issue(event)
        elif kind == "return":
            self.put_back(event)
        elif kind == "reprice":
            wh = self.reprice(event)
        elif kind == "void":
            wh = self.cancel_advice(event)
        if kind in {"receive", "issue", "return"}:
            self.moves[key] = event
            wh = event["warehouse"]
        if self.journal:
            if kind in {"issue", "return"}:
                self.book_changes([key])
            else:
                self.book_changes(ref for ref, move in self.moves.items() if move["warehouse"] == wh)

    def voucher(self, ticket, as_of):
        event = self.moves[ticket]
        fields = ("ticket", "seq", "month", "kind", "warehouse", "units", "order", "return_ref", "issue")
        rows = []
        pending = amount = 0
        for part in self.material(ticket):
            value = self.value(part)
            is_pending = part.root in self.estimates
            if rows and rows[-1]["source"] == part.root:
                rows[-1]["units"] += part.units
                rows[-1]["minor"] += value
            else:
                rows.append(dict(source=part.root, pending=is_pending, units=part.units, minor=value))
            amount += value
            if is_pending:
                pending += part.units
        for row in rows:
            row["minor"] = str(row["minor"])
        return {**{field: event[field] for field in fields if field in event},
                "as_of": as_of, "minor": str(amount), "pending_units": pending, "layers": rows}

    def balance(self, warehouse, as_of):
        periods = []
        bought = sold = 0
        for month, (receipts, cogs) in sorted(self.periods[warehouse].items()):
            periods.append({"month": month, "received_minor": str(receipts), "cogs_minor": str(cogs)})
            bought += receipts
            sold += cogs
        pending = sum(self.quantities[key] - self.covered[key] for key in self.debts[warehouse])
        return {"warehouse": warehouse, "as_of": as_of, "closed_through": self.closed,
                "on_hand": self.on_hand[warehouse], "pending_units": pending, "received_minor": str(bought),
                "cogs_minor": str(sold), "stock_minor": str(bought - sold), "periods": periods}


def read_cards(events, *, as_of, journal=False):
    cards = Cards(journal)
    for event in islice(events, as_of):
        cards.accept(event)
    return cards
