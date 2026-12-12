const { write } = require('../db/commit');
const { getHandoff, revision, completeHandoff } = require('../db/handoff');
const { replaceTerms } = require('../db/terms');
const { stamp } = require('../db/index_stamp');
const { indexRecovery } = require('./native');
const { reply } = require('./recovery_packet');

function finish(db, binary, ticket) {
  const active = getHandoff(db, ticket);
  if (!active) return [404, { error: 'ticket' }];
  if (active.state !== 'pending') return [200, reply(active)];
  const edition = revision(db, active.doc, active.rev);
  const words = edition.retired ? [] : indexRecovery(binary, edition.body, active.rev, active.dialect);
  return write(db, () => {
    replaceTerms(db, active.doc, words);
    stamp(db, active.doc, active.rev, edition.retired);
    return [200, reply(completeHandoff(db, ticket, 'published'))];
  });
}
module.exports = { finish };
