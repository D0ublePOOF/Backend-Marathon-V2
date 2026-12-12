const { write } = require('../db/commit');
const { getHandoff, revision, completeHandoff } = require('../db/handoff');
const { coverage } = require('../db/index_stamp');
const { publishIndex } = require('./publication');
const { indexRecovery, NativeIndexError } = require('./native');
const { reply } = require('./recovery_packet');

function finish(db, binary, ticket) {
  const pending = getHandoff(db, ticket);
  if (!pending) return [404, { error: 'ticket' }];
  if (pending.state !== 'pending') return [200, reply(pending)];
  const edition = revision(db, pending.doc, pending.rev);
  let words;
  if (!edition.retired && coverage(db, pending.doc).rev === pending.rev) {
    try {
      words = indexRecovery(binary, edition.body, pending.rev, pending.dialect);
    } catch (err) {
      if (!(err instanceof NativeIndexError)) throw err;
      return [503, { error: 'indexer', ...reply(pending) }];
    }
  }
  return write(db, () => {
    // Recheck the receipt as well as the document head after the native process exits.
    const active = getHandoff(db, ticket);
    if (active.state !== 'pending') return [200, reply(active)];
    const observed = coverage(db, active.doc);
    if (observed.rev !== active.rev) {
      return [200, reply(completeHandoff(db, ticket, 'superseded'))];
    }
    publishIndex(db, active.doc, active.rev, edition.retired, words ?? []);
    return [200, reply(completeHandoff(db, ticket, 'published'))];
  });
}

module.exports = { finish };
