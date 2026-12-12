const { write } = require('../db/commit');
const { record } = require('../db/revision');
const { replaceTerms } = require('../db/terms');
const { stamp } = require('../db/index_stamp');
const { indexBody } = require('./native');
const { splice } = require('./bounds');

function save(db, binary, entry) {
  return write(db, () => {
    const before = db.prepare('SELECT * FROM doc WHERE id=?').get(entry.id);
    const rev = before?.rev || 0;
    if (entry.expected !== rev && entry.mode !== 'replace') return [409, { error: 'superseded', rev }];
    let body = entry.text, retired = 0;
    if (entry.mode === 'cut') {
      if (!before || before.retired) return [404, { error: 'unavailable' }];
      body = splice(before.body, entry.from, entry.until, entry.text, entry.unit);
      if (body === null) return [422, { error: 'range' }];
    } else if (entry.mode === 'retire') {
      if (!before || before.retired) return [404, { error: 'unavailable' }];
      body = before.body;
      retired = 1;
    }
    const words = retired ? [] : indexBody(binary, body);
    record(db, entry.id, rev + 1, body, retired);
    replaceTerms(db, entry.id, words);
    stamp(db, entry.id, rev + 1, retired);
    return [before ? 200 : 201, { id: entry.id, rev: rev + 1, body, retired: Boolean(retired) }];
  });
}
module.exports = { save };
