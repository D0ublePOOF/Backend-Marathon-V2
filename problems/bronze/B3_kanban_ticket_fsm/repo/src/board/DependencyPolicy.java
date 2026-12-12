package board;

import wire.Business;

final class DependencyPolicy {
    static void add(MapGraph graph, Card card, Card required) {
        if (card.needs.contains(required.id)) return;
        if (graph.reaches(required.id, card.id)) throw new Business(409, "cycle");
        card.needs.add(required.id);
    }

    interface MapGraph {
        boolean reaches(long from, long target);
    }
}

