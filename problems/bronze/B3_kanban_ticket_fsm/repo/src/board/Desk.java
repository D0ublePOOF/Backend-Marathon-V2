package board;

import wire.*;
import java.util.*;

final class Desk {
    private final Map<Long,Card> cards = new LinkedHashMap<>();
    private final BoardAudit audit = new BoardAudit();
    private final LaneCapacity capacities = new LaneCapacity();
    private long serial;

    synchronized Card create(String lane, String title) {
        if (title == null || title.isBlank() || lane == null || lane.isBlank()) throw new Business(400, "incomplete");
        var card = new Card(++serial, lane, NumberBook.next(cards.values(), lane), title);
        cards.put(card.id, card);
        audit.append(card.id, "opened");
        return card;
    }
    synchronized Card get(long id) {
        var card = cards.get(id);
        if (card == null || card.archived) throw new Business(404, "missing");
        return card;
    }
    synchronized Reply archive(long id) {
        var card = get(id);
        card.archived = true;
        audit.append(id, "archived");
        return ArchiveReceipt.accepted(card);
    }
    synchronized Reply link(long id, long need) {
        var card = get(id);
        get(need);
        if (Dependencies.reaches(cards, need, id)) throw new Business(409, "cycle");
        card.needs.add(need);
        audit.append(id, "dependency:" + need);
        return Reply.ok(card.view());
    }
    synchronized Reply move(List<Long> ids, String state) {
        var batch = ids.stream().distinct().map(this::get).toList();
        for (var card : batch) Progress.check(card, state, cards);
        reserve(batch, state);
        for (var card : batch) {
            var previous = card.state;
            card.state = state;
            audit.append(card.id, "state:" + previous + "->" + state);
        }
        return Reply.ok(batch.stream().map(Card::view).toList());
    }
    synchronized Reply relay(long outgoing, long incoming) {
        move(List.of(outgoing), "done");
        move(List.of(incoming), "active");
        return Reply.ok(Map.of("out", get(outgoing).view(), "in", get(incoming).view()));
    }

    synchronized Reply occupancy() {
        return Reply.ok(Map.of("lanes", FloorReport.snapshot(cards.values(), capacities)));
    }

    synchronized Reply capacity(String lane) {
        long occupied = LaneLoad.current(cards.values()).getOrDefault(lane, 0L);
        return Reply.ok(capacities.view(lane, 0).fields());
    }

    synchronized Reply capacity(CapacityRequest change) {
        capacities.set(change);
        return capacity(change.lane());
    }

    private void reserve(List<Card> batch, String state) {
        var load = LaneLoad.current(cards.values());
        for (var entry : MoveDemand.additional(batch, state).entrySet()) {
            String lane = entry.getKey();
            long occupied = load.getOrDefault(lane, 0L);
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
}
