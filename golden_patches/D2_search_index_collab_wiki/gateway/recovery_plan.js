const { write } = require('../db/commit');
const { getHandoff, revision, reserveHandoff } = require('../db/handoff');
const { reply } = require('./recovery_packet');

function plan(db, request) {
  const { ticket, doc, rev, dialect } = request;
  return write(db, () => {
    const previous = getHandoff(db, ticket);
    if (previous) {
      // A ticket names a document edition across the press and news-wire intakes.
      if (previous.doc !== doc || previous.rev !== rev) {
        return [409, { error: 'ticket', ...reply(previous) }];
      }
      return [200, reply(previous)];
    }
    if (!revision(db, doc, rev)) return [404, { error: 'revision' }];
    const reserved = reserveHandoff(db, ticket, doc, rev, dialect);
    return [201, reply(reserved)];
  });
}

module.exports = { plan };
