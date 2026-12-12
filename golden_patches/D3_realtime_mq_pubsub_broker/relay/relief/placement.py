"""Choose a full group assignment, including rack diversity and prior owners."""
from collections import defaultdict, deque
from dataclasses import dataclass
from errors import Disposition


@dataclass
class Edge:
    to: tuple
    reverse: int
    seats: int
    cost: int


class Residual:
    def __init__(self):
        self.edges = defaultdict(list)

    def link(self, left, right, seats, cost=0):
        forward = Edge(right,len(self.edges[right]),seats,cost)
        backward = Edge(left,len(self.edges[left]),0,-cost)
        self.edges[left].append(forward)
        self.edges[right].append(backward)
        return forward

    def choose(self, start, finish):
        # Reverse edges allow an earlier local assignment to be reassigned.
        while True:
            parents = {}
            distances = {start:0}
            queue = deque([start])
            queued = {start}
            while queue:
                node = queue.popleft()
                queued.remove(node)
                for index,edge in enumerate(self.edges[node]):
                    if edge.seats == 0:
                        continue
                    score = distances[node] + edge.cost
                    if edge.to in distances and score >= distances[edge.to]:
                        continue
                    parents[edge.to] = (node,index)
                    distances[edge.to] = score
                    if edge.to not in queued:
                        queue.append(edge.to)
                        queued.add(edge.to)
            if finish not in parents:
                return
            cursor = finish
            while cursor != start:
                node,index = parents[cursor]
                edge = self.edges[node][index]
                edge.seats -= 1
                self.edges[cursor][edge.reverse].seats += 1
                cursor = node


def reserve(cuts,members,pins):
    by_id = {member["id"]:member for member in members}
    use = defaultdict(int)
    racks = defaultdict(set)
    fixed = defaultdict(list)
    for shard,worker in sorted(pins):
        record,member = cuts.get(shard),by_id.get(worker)
        if record is None or member is None or not record["work"]:
            raise Disposition("IMPOSSIBLE")
        if record["tag"] not in member["tags"] or member["rack"] in racks[shard]:
            raise Disposition("IMPOSSIBLE")
        use[worker] += 1
        fixed[shard].append(worker)
        if use[worker] > member["slots"] or len(fixed[shard]) > record["copies"]:
            raise Disposition("IMPOSSIBLE")
        racks[shard].add(member["rack"])
    return use,racks,fixed


def assigned(req,cuts,members,owners,pins=frozenset()):
    start, finish = ("in",), ("out",)
    network = Residual()
    use,occupied,result = reserve(cuts,members,pins)
    candidates = []
    for member in members:
        network.link(("worker",member["id"]),finish,member["slots"]-use[member["id"]])
    for shard,record in cuts.items():
        if not record["work"]:
            continue
        partition = ("shard",shard)
        network.link(start,partition,record["copies"]-len(result[shard]))
        racks = set()
        for member in members:
            if record["tag"] not in member["tags"] or not member["slots"]:
                continue
            if member["rack"] in occupied[shard]:
                continue
            rack = ("rack",shard,member["rack"])
            if rack not in racks:
                racks.add(rack)
                network.link(partition,rack,1)
            candidates.append((shard,member["id"],rack))
    # A retained pair outweighs the entire lexical tie-break below it. With
    # fixed cardinality, the first differing membership bit decides the list.
    candidates.sort()
    weight = 1 << len(candidates)
    choices = {}
    for i,(shard,member,rack) in enumerate(candidates):
        lexical = 1 << (len(candidates)-i-1)
        prior = weight if (shard,member) in owners else 0
        choices[(shard,member)] = network.link(rack,("worker",member),1,-(prior+lexical))
    network.choose(start,finish)
    for (shard,member),edge in choices.items():
        if edge.seats == 0:
            result[shard].append(member)
    placements = []
    retained = 0
    filled = 0
    for shard,record in cuts.items():
        picked = sorted(result[shard])
        filled += len(picked)
        retained += sum((shard,member) in owners for member in picked)
        target = record["copies"] if record["work"] else 0
        placements.append({"shard":shard,"members":picked,"missing":target-len(picked),
                           "work":record["work"],"floor":record["floor"]})
    return placements,filled,retained
