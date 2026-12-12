const { write } = require('../db/commit');
const { getHandoff, revision, reserveHandoff } = require('../db/handoff');
const { reply } = require('./recovery_packet');

function plan(db, request) {
  return write(db, () => {
    const previous = getHandoff(db, request.ticket);
    if (previous) return [200, reply(previous)];
    const proposed = revision(db, request.doc, request.rev);
    if (!proposed) return [404, { error: 'revision' }];
    return [201, reply(reserveHandoff(db, request.ticket, request.doc, request.rev, request.dialect))];
  });
}

module.exports = { plan };
