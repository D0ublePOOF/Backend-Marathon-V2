const { write } = require('../../db/commit');
const { revision } = require('../../db/handoff');
const { batch, create } = require('../../db/repair/batches');
const { identity } = require('./identity');
const { view } = require('./status');

function plan(db, request) {
  const fingerprint = identity(request.rows);
  return write(db, () => {
    const known = batch(db, request.ticket);
    if (known) {
      if (known.identity !== fingerprint) return [409, { error: 'batch', ticket: request.ticket }];
      return [200, view(db, known)];
    }
    for (const { doc, revision: edited } of request.rows) {
      if (!revision(db, doc, edited)) return [404, { error: 'revision', doc }];
    }
    create(db, { ...request, identity: fingerprint });
    return [201, view(db, batch(db, request.ticket))];
  });
}

module.exports = { plan };
