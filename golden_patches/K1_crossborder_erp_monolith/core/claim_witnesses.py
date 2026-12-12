"""Joint marked counts that can be printed for the claimed lots."""
from .errors import DomainError
from .origin_bounds import stock_network


def feasible_vectors(events, lines):
    try:
        graph, outside, stock = stock_network(events)
        terminals = {}
        for lot, (units, pool) in stock.items():
            terminals[lot] = (units, graph.link(pool, outside, 0, units))
        graph.make_feasible()
    except DomainError as error:
        raise DomainError("recall_evidence") from error

    ends = []
    for line in lines:
        terminal = terminals.get(tuple(line["lot"]))
        if terminal is None or terminal[0] != line["units"]:
            raise DomainError("recall_evidence")
        ends.append(terminal)

    marked = [0] * len(ends)

    def visit(index):
        if index == len(ends):
            yield tuple(marked)
            return
        units, edge = ends[index]
        pool = graph.to[edge ^ 1]
        before = graph.capacity.copy()
        count = graph.capacity[edge ^ 1]
        graph.capacity[edge] = graph.capacity[edge ^ 1] = 0

        # With this edge withheld, a residual path from pool to outside can
        # replace a marked terminal unit. A path back can claim one more.
        count -= graph.send(pool, outside, count)
        while True:
            marked[index] = count
            yield from visit(index + 1)
            if count == units or not graph.send(outside, pool, 1):
                break
            count += 1
        graph.capacity = before

    yield from visit(0)
