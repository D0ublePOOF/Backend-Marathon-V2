const { InputError } = require('../validation');
const states = new Set(['any','acked','dead','ready','leased','delayed']);

function paging(value, filtered) {
  const after = value.after ?? 0, limit = value.limit ?? 25;
  if (!Number.isSafeInteger(after) || after < 0 || !Number.isSafeInteger(limit) || limit < 1 || limit > 80) throw new InputError();
  if (!filtered) return { after, limit };
  const state = value.state ?? 'any';
  if (!states.has(state)) throw new InputError();
  return { after, limit, state };
}
module.exports = { paging };
