const MONEY_FIELDS = new Set(['balance', 'cents']);

function present(reply, exact) {
  if (Array.isArray(reply)) return reply.map(item => present(item, exact));
  if (!reply || typeof reply !== 'object') return reply;
  return Object.fromEntries(Object.entries(reply).map(([key, value]) => {
    if (!MONEY_FIELDS.has(key) || typeof value !== 'string') return [key, present(value, exact)];
    const number = Number(value);
    return [key, exact || !Number.isSafeInteger(number) ? value : number];
  }));
}
module.exports = { present };
