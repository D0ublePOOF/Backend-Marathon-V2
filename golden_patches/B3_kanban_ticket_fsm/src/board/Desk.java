package board;

import wire.*;
import java.util.*;

final class Desk implements MovePlan.DeskAccess {
    private final Map<Long,Card> cards = new LinkedHashMap<>();
    private final BoardAudit audit = new BoardAudit();
    private final LaneCapacity capacities = new LaneCapacity();
    private long serial;

    synchronized Card create(String lane, String title) {
        String laneKey = LaneKey.of(lane);
        if (title == null || title.isBlank() || laneKey.isEmpty()) throw new Business(400, "incomplete");
        var card = CardFactory.open(++serial, laneKey, NumberBook.next(cards.values(), laneKey), title);
        cards.put(card.id, card);
        audit.append(card.id, "opened");
        return card;
    }
    public synchronized Card get(long id) {
        return CardQuery.active(cards, id);
    }
    synchronized Reply archive(long id) {
        var card = get(id);
        CardLifecycle.archive(card);
        audit.append(id, "archived");
        return ArchiveReceipt.accepted(card);
    }
    synchronized Reply link(long id, long need) {
        var card = get(id);
        var required = get(need);
        if (!card.needs.contains(need)) {
            DependencyPolicy.add((from, target) -> Dependencies.reaches(cards, from, target), card, required);
            audit.append(id, "dependency:" + need);
        }
        return Reply.ok(card.view());
    }
    synchronized Reply move(List<Long> ids, String state) {
        var batch = MovePlan.prepare(ids, state, this);
        reserve(batch, state);
        for (var card : batch) {
            if (card.state.equals(state)) continue;
            var previous = card.state;
            card.state = state;
            audit.append(card.id, "state:" + previous + "->" + state);
        }
        return Reply.ok(batch.stream().map(Card::view).toList());
    }
    synchronized Reply relay(long outgoing, long incoming) {
        if (outgoing == incoming) throw new Business(400, "same_card");
        Card out = get(outgoing);
        Card in = get(incoming);
        if (out.state.equals("done") && in.state.equals("active")) {
            return Reply.ok(Map.of("out", out.view(), "in", in.view()));
        }
        if (!out.state.equals("active") || !in.state.equals("open")) throw new Business(409, "state");
        Progress.check(out, "done", cards);
        long active = LaneLoad.current(cards.values()).getOrDefault(in.lane, 0L);
        long after = active + (out.lane.equals(in.lane) ? 0 : 1);
        if (!capacities.permits(in.lane, after)) throw new Business(409, "capacity");
        move(List.of(outgoing), "done");
        move(List.of(incoming), "active");
        return Reply.ok(Map.of("out", out.view(), "in", in.view()));
    }

    synchronized Reply occupancy() {
        return Reply.ok(Map.of("lanes", FloorReport.snapshot(cards.values(), capacities)));
    }

    synchronized Reply capacity(String lane) {
        long occupied = LaneLoad.current(cards.values()).getOrDefault(lane, 0L);
        return Reply.ok(capacities.view(lane, occupied).fields());
    }

    synchronized Reply capacity(CapacityRequest change) {
        long active = LaneLoad.current(cards.values()).getOrDefault(change.lane(), 0L);
        if (active > change.limit()) throw new Business(409, "occupied");
        capacities.set(change);
        return capacity(change.lane());
    }

    private void reserve(List<Card> batch, String state) {
        var load = LaneLoad.current(cards.values());
        for (var entry : MoveDemand.additional(batch, state).entrySet()) {
            String lane = entry.getKey();
            long occupied = load.getOrDefault(lane, 0L) + entry.getValue();
            if (!capacities.permits(lane, occupied)) throw new Business(409, "capacity");
        }
    }

    synchronized List<Map<String,Object>> roster(String lane) {
        return LaneRoster.read(cards.values(), lane);
    }
    synchronized List<String> report(AuditPage page) {
        return audit.snapshot().stream().skip(page.offset()).limit(page.limit()).toList();
    }
    synchronized Reply lookup(long id) { return Reply.ok(get(id).view()); }
    synchronized Reply open(String lane, String title) { return Reply.created(create(lane, title).view()); }
    public synchronized Map<Long,Card> cards() { return Collections.unmodifiableMap(cards); }
}
