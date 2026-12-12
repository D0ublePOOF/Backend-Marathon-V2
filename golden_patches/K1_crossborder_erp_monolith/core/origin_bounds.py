"""Find tight integer origin counts over the stock that existed at each operation."""
from collections import deque

from .errors import DomainError


class BoundedFlow:
    def __init__(self):
        self.edges = []
        self.to = []
        self.capacity = []
        self.balance = []

    def node(self):
        self.edges.append([])
        self.balance.append(0)
        return len(self.edges) - 1

    def link(self, a, b, low, high):
        edge = len(self.to)
        self.to.extend((b, a))
        self.capacity.extend((high - low, 0))
        self.edges[a].append(edge)
        self.edges[b].append(edge + 1)
        self.balance[a] -= low
        self.balance[b] += low
        return edge

    def send(self, start, finish, limit):
        sent = 0
        while sent < limit:
            parent = [-1] * len(self.edges)
            parent[start] = -2
            queue = deque([start])
            while queue and parent[finish] == -1:
                node = queue.popleft()
                for edge in self.edges[node]:
                    dest = self.to[edge]
                    if self.capacity[edge] and parent[dest] == -1:
                        parent[dest] = edge
                        queue.append(dest)
                        if dest == finish:
                            break
            if parent[finish] == -1:
                break
            route = []
            node = finish
            while node != start:
                edge = parent[node]
                route.append(edge)
                node = self.to[edge ^ 1]
            amount = min(limit - sent, min(self.capacity[edge] for edge in route))
            for edge in route:
                self.capacity[edge] -= amount
                self.capacity[edge ^ 1] += amount
            sent += amount
        return sent

    def make_feasible(self):
        source, sink = self.node(), self.node()
        artificial = []
        demand = 0
        for node, balance in enumerate(self.balance):
            if balance > 0:
                artificial.append(self.link(source, node, 0, balance))
                demand += balance
            elif balance < 0:
                artificial.append(self.link(node, sink, 0, -balance))
        if self.send(source, sink, demand) != demand:
            raise DomainError("origin_evidence_conflict")
        for edge in artificial:
            self.capacity[edge] = self.capacity[edge ^ 1] = 0


def stock_network(events):
    graph = BoundedFlow()
    outside = graph.node()
    stock = {}

    def deposit(line, source):
        lot = tuple(line["lot"])
        pool = graph.node()
        old_units = 0
        if lot in stock:
            old_units, old_pool = stock[lot]
            graph.link(old_pool, pool, 0, old_units)
        graph.link(source, pool, *line["marked"])
        stock[lot] = (old_units + line["units"], pool)

    for event in events:
        if event["kind"] == "receipt":
            deposit(event["output"], outside)
            continue
        mixer = graph.node()
        for line in event["inputs"]:
            lot = tuple(line["lot"])
            if lot not in stock or stock[lot][0] < line["units"]:
                raise DomainError("origin_evidence_conflict")
            units, previous = stock[lot]
            remaining = units - line["units"]
            remainder = graph.node()
            graph.link(previous, remainder, 0, remaining)
            graph.link(previous, mixer, *line["marked"])
            stock[lot] = (remaining, remainder)
        for line in event["outputs"]:
            deposit(line, mixer)
        graph.link(mixer, outside, *event["loss"]["marked"])

    return graph, outside, stock


def tight_range(events, selected):
    graph, outside, stock = stock_network(events)
    declaration = graph.node()
    units = 0
    for lot, (count, pool) in stock.items():
        destination = outside
        if lot in selected:
            units += count
            destination = declaration
        graph.link(pool, destination, 0, count)
    claim = graph.link(declaration, outside, 0, units)
    graph.make_feasible()
    if not selected <= stock.keys():
        raise DomainError("unknown_origin_lot", 404)

    # The flow through the claim edge is the number printed on the declaration.
    # Remove that edge. Each residual path in the opposite direction closes a cycle
    # with it, so it changes the claim without invalidating any other count.
    initial = graph.capacity[claim ^ 1]
    graph.capacity[claim] = graph.capacity[claim ^ 1] = 0
    maximum = initial + graph.send(outside, declaration, units - initial)
    minimum = maximum - graph.send(declaration, outside, maximum)
    return units, minimum, maximum
