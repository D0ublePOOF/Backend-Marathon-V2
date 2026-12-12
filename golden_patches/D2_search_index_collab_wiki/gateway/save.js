const { write } = require('../db/commit');
const { record } = require('../db/revision');
const { indexBody, NativeIndexError } = require('./native');
const { publishIndex } = require('./publication');
const { splice } = require('./bounds');

function current(db, id) {
  return db.prepare('SELECT id,rev,body,retired FROM doc WHERE id=?').get(id);
}

function conflict(rev) {
  return [409, { error: 'superseded', rev }];
}

function edit(entry, before) {
  if (entry.mode === 'replace') return { body: entry.text, retired: 0 };
  if (!before || before.retired) return { failure: [404, { error: 'unavailable' }] };
  if (entry.mode === 'retire') return { body: before.body, retired: 1 };
  const body = splice(before.body, entry.from, entry.until, entry.text, entry.unit);
  if (body === null) return { failure: [422, { error: 'range' }] };
  return { body, retired: 0 };
}

function save(db, binary, entry) {
  const before = current(db, entry.id);
  const rev = before?.rev ?? 0;
  if (entry.expected !== rev) return conflict(rev);
  const { body, retired, failure } = edit(entry, before);
  if (failure) return failure;
  let words;
  try {
    words = retired ? [] : indexBody(binary, body);
  } catch (err) {
    if (!(err instanceof NativeIndexError)) throw err;
    return [503, { error: 'indexer' }];
  }
  return write(db, () => {
    const committedRev = current(db, entry.id)?.rev ?? 0;
    if (committedRev !== rev) return conflict(committedRev);
    const next = rev + 1;
    record(db, entry.id, next, body, retired);
    publishIndex(db, entry.id, next, retired, words);
    return [before ? 200 : 201, { id: entry.id, rev: next, body, retired: Boolean(retired) }];
  });
}

module.exports = { save };
