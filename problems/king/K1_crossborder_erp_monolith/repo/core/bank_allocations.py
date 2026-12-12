"""Exact whole-voucher assignments for one statement and one set of manual claims."""
from collections import defaultdict
from functools import lru_cache


def exact_groups(refs, faces, target):
    """Each voucher is positive and may appear once in a group."""
    if target == 0:
        yield ()
        return
    for i, ref in enumerate(refs):
        rest = target - faces[ref]
        if rest >= 0:
            for tail in exact_groups(refs[i + 1:], faces, rest):
                yield (ref, *tail)


def components(groups):
    """Two lines can compete only through a voucher in an exact completion."""
    by_ref = defaultdict(set)
    by_line = {}
    for line, choices in groups.items():
        refs = {ref for group, filled in choices if filled for ref in group}
        by_line[line] = refs
        for ref in refs:
            by_ref[ref].add(line)
    pending = set(groups)
    while pending:
        head = min(pending)
        pending.remove(head)
        stack, component = [head], []
        while stack:
            line = stack.pop()
            component.append(line)
            for ref in by_line[line]:
                neighbors = pending.intersection(by_ref[ref])
                stack.extend(neighbors)
                pending.difference_update(neighbors)
        yield sorted(component)


def solve_component(lines, groups, amounts):
    refs = sorted({ref for line in lines for group, _ in groups[line] for ref in group})
    bit = {ref: 1 << i for i, ref in enumerate(refs)}
    options = [
        [(sum(bit[ref] for ref in group), filled) for group, filled in groups[line]]
        for line in lines
    ]

    @lru_cache(maxsize=None)
    def optimum(i, used):
        if i == len(lines):
            return (0, 0)
        return max(score(i, used, mask, filled)
                   for mask, filled in options[i] if not mask & used)

    def score(i, used, mask, filled):
        count, minor = optimum(i + 1, used | mask)
        return (count + 1, minor + amounts[lines[i]]) if filled else (count, minor)

    # Follow every optimal edge of the state graph. Multiple prefixes that use
    # the same vouchers have identical continuations and need one visit.
    result = {}
    frontier = {0}
    for i, line in enumerate(lines):
        union, intersection = 0, (1 << len(refs)) - 1
        full = skip = False
        following = set()
        for used in frontier:
            best = optimum(i, used)
            for mask, filled in options[i]:
                if mask & used or score(i, used, mask, filled) != best:
                    continue
                following.add(used | mask)
                union |= mask
                intersection &= mask
                full |= filled
                skip |= not filled
        result[line] = (
            {ref for ref in refs if bit[ref] & union},
            {ref for ref in refs if bit[ref] & intersection}, full, skip,
        )
        frontier = following
    return optimum(0, 0), result


def row_result(line, amount, locked, possible, required, filled, may_skip, faces):
    possible = possible | locked
    required = required | locked
    if sum(faces[r] for r in locked) == amount:
        status = "manual"
    elif filled and not may_skip and possible == required:
        status = "confirmed"
    elif filled:
        status = "review"
    else:
        status = "partial" if locked else "unmatched"
    return {"line": line, "minor": str(amount), "locked": sorted(locked), "status": status,
            "possible": sorted(possible), "required": sorted(required), "may_skip": may_skip}


def allocate(lines, faces, locks, unavailable):
    reserved = set().union(*locks.values())
    free = faces.keys() - reserved - unavailable
    amounts, groups = {}, {}
    for row in lines:
        line = row["line"]
        amounts[line] = int(row["minor"])
        residual = amounts[line] - sum(faces[ref] for ref in locks[line])
        eligible = sorted(free.intersection(row["refs"]))
        choices = [(group, True) for group in exact_groups(eligible, faces, residual)]
        if residual:
            choices.append(((), False))
        groups[line] = choices

    count = minor = 0
    support = {}
    for part in components(groups):
        (n, value), rows = solve_component(part, groups, amounts)
        count += n
        minor += value
        support.update(rows)
    rows = [
        row_result(line, amounts[line], locks[line], *support[line], faces)
        for line in sorted(amounts)
    ]
    return {"matched": count, "minor": str(minor)}, rows
