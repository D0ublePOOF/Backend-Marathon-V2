const { statement } = require('./query');

function batch(db, ticket) {
  return statement(db, 'batch').get({ ticket });
}

function create(db, request) {
  const { ticket, identity, dialect, rows } = request;
  statement(db, 'insert_batch').run({ ticket, identity, dialect });
  const insert = statement(db, 'insert_item');
  rows.forEach((row, position) => insert.run({ ticket, position, ...row }));
}

function summary(db, ticket) {
  const counts = { queued: 0, leased: 0, published: 0, superseded: 0 };
  for (const { state, total } of statement(db, 'summary').all({ ticket })) counts[state] = total;
  return counts;
}

module.exports = { batch, create, summary };
