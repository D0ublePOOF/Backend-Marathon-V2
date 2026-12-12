"""Signed cent sheets with fixed warehouse and fee margins."""

from fractions import Fraction
from heapq import heappop, heappush
from math import gcd, lcm
import re
from .errors import DomainError


def rejected():
    raise DomainError("freight_unbalanced")


def normalized(matrix, charges):
    if not isinstance(matrix, dict) or set(matrix) != {"columns", "weights"}:
        raise DomainError("freight_packet", 422)
    cols, rows = matrix["columns"], matrix["weights"]
    if not isinstance(cols, dict) or not 1 <= len(cols) <= 32 or not isinstance(rows, dict):
        raise DomainError("freight_packet", 422)
    if set(rows) != {code for code, _, _ in charges}:
        raise DomainError("freight_packet", 422)
    columns = {}
    for name, value in sorted(cols.items()):
        if (
            not name.strip()
            or len(name.encode("utf8")) > 96
            or not isinstance(value, str)
            or not re.fullmatch(r"-?(0|[1-9][0-9]{0,44})", value)
        ):
            raise DomainError("freight_packet", 422)
        columns[name] = int(value)
    weights = {}
    for code in sorted(rows):
        row = rows[code]
        if not isinstance(row, dict) or not row.keys() <= columns.keys():
            raise DomainError("freight_packet", 422)
        values = {}
        for name, weight in sorted(row.items()):
            if not isinstance(weight, str) or not re.fullmatch(r"(0|[1-9][0-9]{0,17})", weight):
                raise DomainError("freight_packet", 422)
            if int(weight):
                values[name] = int(weight)
        divisor = gcd(*values.values())
        weights[code] = {name: v // divisor for name, v in values.items()}
    return {"columns": columns, "weights": weights}


def shares_for(grid, charges, warehouses):
    names = [warehouse for warehouse, _ in warehouses]
    if set(names) != set(grid["columns"]):
        rejected()
    source, row_targets = [], []
    for code, minor, rate in charges:
        exact = int(minor) * Fraction(rate)
        weights = [units * grid["weights"][code].get(w, 0) for w, units in warehouses]
        denominator = sum(weights)
        if not denominator and exact:
            rejected()
        source.append([exact * weight / (denominator or 1) for weight in weights])
        row_targets.append(round(exact))
    assigned = controlled(source, row_targets, [grid["columns"][w] for w in names])
    return [
        {"code": item[0], "cells": [{"warehouse": w, "minor": str(a)} for w, a in zip(names, row)]}
        for item, row in zip(charges, assigned)
    ]


def bounds(exact, row_totals, col_totals):
    lows = [[v.numerator // v.denominator for v in row] for row in exact]
    rows = [goal - sum(row) for goal, row in zip(row_totals, lows)]
    cols = [goal - sum(row[j] for row in lows) for j, goal in enumerate(col_totals)]
    if min(rows + cols) < 0 or sum(rows) != sum(cols):
        rejected()
    return lows, rows, cols


def controlled(exact, row_totals, col_totals):
    lows, rows, cols = bounds(exact, row_totals, col_totals)
    width, height = len(cols), len(rows)
    fractional = [
        (i, j, value - lows[i][j])
        for i, row in enumerate(exact)
        for j, value in enumerate(row)
        if value.denominator != 1
    ]
    scale = lcm(*(value.denominator for _, _, value in fractional))
    # Every feasible solution rounds up the same number of cells. In a cost tie,
    # higher bits correspond to the earlier cells of the published sheet.
    tie_base = 1 << len(fractional)
    start, finish = width + height, width + height + 1
    graph = [[] for _ in range(finish + 1)]

    def add(a, b, capacity, cost):
        direct = [b, len(graph[b]), capacity, cost]
        reverse = [a, len(graph[a]), 0, -cost]
        graph[a].append(direct)
        graph[b].append(reverse)
        return direct

    for i, need in enumerate(rows):
        add(start, i, need, 0)
    for j, need in enumerate(cols):
        add(height + j, finish, need, 0)
    choices = []
    for rank, (i, j, fraction) in enumerate(fractional):
        primary = 2 * (scale - int(scale * fraction))
        bit = 1 << (len(fractional) - rank - 1)
        choices.append((i, j, add(i, height + j, 1, primary * tie_base + tie_base - bit)))

    potentials = [0] * len(graph)
    for _ in range(sum(rows)):
        distances = [None] * len(graph)
        parents = [None] * len(graph)
        distances[start] = 0
        queue = [(0, start)]
        while queue:
            dist, node = heappop(queue)
            if distances[node] != dist:
                continue
            for idx, (to, _, capacity, cost) in enumerate(graph[node]):
                if not capacity:
                    continue
                candidate = dist + cost + potentials[node] - potentials[to]
                if distances[to] is None or candidate < distances[to]:
                    distances[to], parents[to] = candidate, (node, idx)
                    heappush(queue, (candidate, to))
        if distances[finish] is None:
            rejected()
        for node, dist in enumerate(distances):
            if dist is not None:
                potentials[node] += dist
        node = finish
        while node != start:
            prev, idx = parents[node]
            edge = graph[prev][idx]
            edge[2] -= 1
            graph[node][edge[1]][2] += 1
            node = prev
    for i, j, edge in choices:
        if edge[2] == 0:
            lows[i][j] += 1
    return lows
