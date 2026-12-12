const { object, whole, string } = require('./scalars');

function readPlan(profile, input) {
  if (!object(input) || !string(input.ticket, 128) || !Array.isArray(input.rows) || !whole(input.rows.length, 1, 100)) return null;
  const { id, rev } = profile.fields;
  const rows = [];
  const docs = new Set();
  for (const row of input.rows) {
    if (!object(row) || !string(row[id]) || !whole(row[rev], 1, Number.MAX_SAFE_INTEGER) || docs.has(row[id])) return null;
    docs.add(row[id]);
    rows.push({ doc: row[id], revision: row[rev] });
  }
  return { ticket: input.ticket, dialect: profile.unit === 'byte' ? 'byte' : 'scalar', rows };
}

module.exports = { readPlan };
