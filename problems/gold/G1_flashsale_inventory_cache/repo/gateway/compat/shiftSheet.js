const actions = new Map([['ship', 'confirm'], ['void', 'cancel']]);

function fromCounter(sku, form) {
  if (!Array.isArray(form.tickets)) throw new TypeError('Invalid ticket list');
  const items = form.tickets.map(ticket => {
    if (!ticket || typeof ticket.choice !== 'string') throw new TypeError('Missing ticket action');
    const action = actions.get(ticket.choice.toLowerCase());
    if (!action) throw new TypeError('Unknown ticket action');
    return { reservation_id: ticket.pick, action };
  });
  const request = { sku, sheet: form.book, expected_revision: form.revision, items };
  if (form.cutoff !== undefined) request.cutoff = form.cutoff;
  return request;
}

function clock(value) {
  if (typeof value === 'string' && /^(?:0|[1-9][0-9]*)$/.test(value)) {
    const time = Number(value);
    if (Number.isSafeInteger(time)) return time;
  }
  if (Number.isSafeInteger(value) && value >= 0) return value;
  throw new TypeError('Invalid scanner time');
}

function stageCard(sku, card) {
  const form = { ...card };
  if (card.cutoff !== undefined) form.cutoff = clock(card.cutoff);
  return {
    ...fromCounter(sku, form), station: 'counter', now: clock(card.at),
    ...(card.expiresAt === undefined ? {} : { expires_at: clock(card.expiresAt) }),
  };
}

function applyCard(sku, sheet, card) {
  return { sku, sheet, station: 'counter', now: clock(card.at) };
}

module.exports = { fromCounter, stageCard, applyCard };
