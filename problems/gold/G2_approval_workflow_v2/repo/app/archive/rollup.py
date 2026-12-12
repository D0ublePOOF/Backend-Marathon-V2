from collections import Counter


def decision_rollup(ticket):
    keys = ((row["round_no"],row["node_index"],row["decision"]) for row in ticket["records"])
    return [{"round": rnd, "stage": stage, "result": result, "ballots": n}
            for (rnd,stage,result),n in sorted(Counter(keys).items())]
