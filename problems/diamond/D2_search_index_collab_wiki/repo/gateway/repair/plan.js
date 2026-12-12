const { write } = require('../../db/commit');
const { revision } = require('../../db/handoff');
const { batch, create } = require('../../db/repair/batches');
const { identity } = require('./identity');
const { view } = require('./status');

function plan(db, request) {
  return write(db, () => {
    const known = batch(db, request.ticket);
    if (known) return [200, view(db, known)];
    for (const row of request.rows) {
      if (!revision(db, row.doc, row.revision)) return [404, { error: 'revision', doc: row.doc }];
    }
    create(db, { ...request, identity: identity(request.rows) });
    return [201, view(db, batch(db, request.ticket))];
  });
}

module.exports = { plan };
